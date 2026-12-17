"""Database persistence service for normalized security events and entities."""

from datetime import datetime
import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.auth import User
from app.db.models.events import (
    Account,
    Device,
    ImportedDataset,
    IPAddress,
    Resource,
    SecurityEvent,
)
from app.engine.ingestion.parser import NormalizedEventRow, parse_event_bytes
from app.schemas.events import (
    AccountBrief,
    DatasetImportResponse,
    DeviceBrief,
    InvalidRowSample,
    IPBrief,
    ResourceBrief,
    SecurityEventItem,
)
from app.services.audit import record_audit_event

PRIVILEGE_SENSITIVITY = {
    "standard": 40,
    "service": 70,
    "privileged": 85,
}


def to_event_item(ev: SecurityEvent) -> SecurityEventItem:
    """Serialize ORM SecurityEvent into API response contract."""
    return SecurityEventItem(
        id=ev.id,
        dataset_id=ev.dataset_id,
        event_timestamp=ev.event_timestamp,
        event_type=ev.event_type,
        outcome=ev.outcome,
        source_system=ev.source_system,
        is_synthetic=ev.is_synthetic,
        account=AccountBrief(
            id=ev.account.id,
            username=ev.account.username,
            department=ev.account.department,
            privilege_tier=ev.account.privilege_tier,
            sensitivity_score=ev.account.sensitivity_score,
        ),
        device=(
            DeviceBrief(
                id=ev.device.id,
                fingerprint=ev.device.fingerprint,
                os_name=ev.device.os_name,
                browser=ev.device.browser,
                is_managed=ev.device.is_managed,
            )
            if ev.device
            else None
        ),
        ip_address=(
            IPBrief(
                id=ev.ip_address.id,
                ip=ev.ip_address.ip,
                country=ev.ip_address.country,
                city=ev.ip_address.city,
                latitude=ev.ip_address.latitude,
                longitude=ev.ip_address.longitude,
                is_vpn_or_tor=ev.ip_address.is_vpn_or_tor,
            )
            if ev.ip_address
            else None
        ),
        resource=(
            ResourceBrief(
                id=ev.resource.id,
                name=ev.resource.name,
                category=ev.resource.category,
                sensitivity_level=ev.resource.sensitivity_level,
            )
            if ev.resource
            else None
        ),
        normalized_details=ev.normalized_details,
    )


async def ingest_dataset_file(
    db: AsyncSession,
    *,
    filename: str,
    content: bytes,
    actor: User,
    is_synthetic: bool = True,
    ip_address: str | None = None,
) -> DatasetImportResponse:
    """Parse, deduplicate, normalize entities, and persist a security event dataset."""
    parsed = parse_event_bytes(filename, content)

    candidate_hashes = [r.raw_hash for r in parsed.valid_rows]
    existing_hashes: set[str] = set()
    if candidate_hashes:
        # Query existing hashes in chunks to remain well within Postgres parameter limits
        for start in range(0, len(candidate_hashes), 500):
            chunk = candidate_hashes[start : start + 500]
            rows = (
                await db.execute(
                    select(SecurityEvent.raw_hash).where(SecurityEvent.raw_hash.in_(chunk))
                )
            ).scalars().all()
            existing_hashes.update(rows)

    new_rows = [r for r in parsed.valid_rows if r.raw_hash not in existing_hashes]
    db_duplicates = len(parsed.valid_rows) - len(new_rows)
    total_duplicates = parsed.batch_duplicate_count + db_duplicates

    dataset = ImportedDataset(
        filename=filename[:255],
        file_format=parsed.file_format,
        file_sha256=parsed.file_sha256,
        total_rows=parsed.total_rows,
        inserted_rows=len(new_rows),
        duplicate_rows=total_duplicates,
        invalid_rows=len(parsed.invalid_rows),
        invalid_row_samples=parsed.invalid_rows[:15],
        is_synthetic=is_synthetic,
        uploaded_by=actor.id,
    )
    db.add(dataset)
    await db.flush()

    if new_rows:
        account_map = await _upsert_accounts(db, new_rows)
        device_map = await _upsert_devices(db, new_rows)
        ip_map = await _upsert_ips(db, new_rows)
        resource_map = await _upsert_resources(db, new_rows)

        for row in new_rows:
            ev = SecurityEvent(
                dataset_id=dataset.id,
                event_timestamp=row.event_timestamp,
                event_type=row.event_type,
                outcome=row.outcome,
                account_id=account_map[row.username].id,
                device_id=device_map[row.device_fingerprint].id
                if row.device_fingerprint
                else None,
                ip_id=ip_map[row.ip].id if row.ip else None,
                resource_id=resource_map[row.resource_name].id if row.resource_name else None,
                raw_hash=row.raw_hash,
                source_system=row.source_system,
                is_synthetic=is_synthetic,
                normalized_details=row.normalized_details,
            )
            db.add(ev)

    await record_audit_event(
        db,
        action="events.import",
        target_type="imported_dataset",
        target_id=str(dataset.id),
        actor_user_id=actor.id,
        actor_username=actor.username,
        ip_address=ip_address,
        details={
            "filename": dataset.filename,
            "total_rows": dataset.total_rows,
            "inserted_rows": dataset.inserted_rows,
            "duplicate_rows": dataset.duplicate_rows,
            "invalid_rows": dataset.invalid_rows,
            "is_synthetic": is_synthetic,
        },
    )
    await db.commit()
    await db.refresh(dataset)

    return DatasetImportResponse(
        dataset_id=dataset.id,
        filename=dataset.filename,
        file_format=dataset.file_format,
        file_sha256=dataset.file_sha256,
        total_rows=dataset.total_rows,
        inserted_rows=dataset.inserted_rows,
        duplicate_rows=dataset.duplicate_rows,
        invalid_rows=dataset.invalid_rows,
        is_synthetic=dataset.is_synthetic,
        invalid_row_samples=[
            InvalidRowSample(**sample) for sample in dataset.invalid_row_samples
        ],
        created_at=dataset.created_at,
    )


async def _upsert_accounts(
    db: AsyncSession, rows: list[NormalizedEventRow]
) -> dict[str, Account]:
    usernames = {r.username for r in rows}
    existing = list(
        (await db.execute(select(Account).where(Account.username.in_(usernames)))).scalars().all()
    )
    mapping = {acc.username: acc for acc in existing}

    for row in rows:
        acc = mapping.get(row.username)
        if acc is None:
            acc = Account(
                username=row.username,
                email=row.email,
                department=row.department,
                privilege_tier=row.privilege_tier,
                sensitivity_score=PRIVILEGE_SENSITIVITY.get(row.privilege_tier, 40),
                first_seen_at=row.event_timestamp,
                last_seen_at=row.event_timestamp,
            )
            db.add(acc)
            mapping[row.username] = acc
        else:
            if row.event_timestamp < acc.first_seen_at:
                acc.first_seen_at = row.event_timestamp
            if row.event_timestamp > acc.last_seen_at:
                acc.last_seen_at = row.event_timestamp
            if row.email and not acc.email:
                acc.email = row.email
            if row.department and not acc.department:
                acc.department = row.department
    await db.flush()
    return mapping


async def _upsert_devices(
    db: AsyncSession, rows: list[NormalizedEventRow]
) -> dict[str, Device]:
    fps = {r.device_fingerprint for r in rows if r.device_fingerprint}
    if not fps:
        return {}
    existing = list(
        (await db.execute(select(Device).where(Device.fingerprint.in_(fps)))).scalars().all()
    )
    mapping = {d.fingerprint: d for d in existing}

    for row in rows:
        if not row.device_fingerprint:
            continue
        dev = mapping.get(row.device_fingerprint)
        if dev is None:
            dev = Device(
                fingerprint=row.device_fingerprint,
                os_name=row.os_name,
                browser=row.browser,
                is_managed=row.is_managed_device,
                first_seen_at=row.event_timestamp,
                last_seen_at=row.event_timestamp,
            )
            db.add(dev)
            mapping[row.device_fingerprint] = dev
        else:
            if row.event_timestamp < dev.first_seen_at:
                dev.first_seen_at = row.event_timestamp
            if row.event_timestamp > dev.last_seen_at:
                dev.last_seen_at = row.event_timestamp
    await db.flush()
    return mapping


async def _upsert_ips(
    db: AsyncSession, rows: list[NormalizedEventRow]
) -> dict[str, IPAddress]:
    ips = {r.ip for r in rows if r.ip}
    if not ips:
        return {}
    existing = list(
        (await db.execute(select(IPAddress).where(IPAddress.ip.in_(ips)))).scalars().all()
    )
    mapping = {item.ip: item for item in existing}

    for row in rows:
        if not row.ip:
            continue
        ip_obj = mapping.get(row.ip)
        if ip_obj is None:
            ip_obj = IPAddress(
                ip=row.ip,
                country=row.country,
                city=row.city,
                latitude=row.latitude,
                longitude=row.longitude,
                is_vpn_or_tor=row.is_vpn_or_tor,
                first_seen_at=row.event_timestamp,
                last_seen_at=row.event_timestamp,
            )
            db.add(ip_obj)
            mapping[row.ip] = ip_obj
        else:
            if row.event_timestamp < ip_obj.first_seen_at:
                ip_obj.first_seen_at = row.event_timestamp
            if row.event_timestamp > ip_obj.last_seen_at:
                ip_obj.last_seen_at = row.event_timestamp
            if row.is_vpn_or_tor:
                ip_obj.is_vpn_or_tor = True
    await db.flush()
    return mapping


async def _upsert_resources(
    db: AsyncSession, rows: list[NormalizedEventRow]
) -> dict[str, Resource]:
    names = {r.resource_name for r in rows if r.resource_name}
    if not names:
        return {}
    existing = list(
        (await db.execute(select(Resource).where(Resource.name.in_(names)))).scalars().all()
    )
    mapping = {res.name: res for res in existing}

    for row in rows:
        if not row.resource_name:
            continue
        res = mapping.get(row.resource_name)
        if res is None:
            res = Resource(
                name=row.resource_name,
                category=row.resource_category,
                sensitivity_level=row.resource_sensitivity,
                first_seen_at=row.event_timestamp,
                last_seen_at=row.event_timestamp,
            )
            db.add(res)
            mapping[row.resource_name] = res
        else:
            if row.event_timestamp < res.first_seen_at:
                res.first_seen_at = row.event_timestamp
            if row.event_timestamp > res.last_seen_at:
                res.last_seen_at = row.event_timestamp
    await db.flush()
    return mapping


async def query_security_events(
    db: AsyncSession,
    *,
    limit: int = 50,
    offset: int = 0,
    search: str | None = None,
    event_type: str | None = None,
    outcome: str | None = None,
    dataset_id: uuid.UUID | None = None,
) -> tuple[list[SecurityEvent], int]:
    """Query normalized security events with filtering and pagination."""
    stmt = (
        select(SecurityEvent)
        .join(Account, SecurityEvent.account_id == Account.id)
        .outerjoin(IPAddress, SecurityEvent.ip_id == IPAddress.id)
        .outerjoin(Device, SecurityEvent.device_id == Device.id)
        .outerjoin(Resource, SecurityEvent.resource_id == Resource.id)
    )
    count_stmt = (
        select(func.count(SecurityEvent.id))
        .join(Account, SecurityEvent.account_id == Account.id)
        .outerjoin(IPAddress, SecurityEvent.ip_id == IPAddress.id)
        .outerjoin(Device, SecurityEvent.device_id == Device.id)
        .outerjoin(Resource, SecurityEvent.resource_id == Resource.id)
    )

    if search and search.strip():
        pattern = f"%{search.strip()}%"
        search_clause = or_(
            Account.username.ilike(pattern),
            IPAddress.ip.ilike(pattern),
            IPAddress.country.ilike(pattern),
            Device.fingerprint.ilike(pattern),
            Resource.name.ilike(pattern),
            SecurityEvent.event_type.ilike(pattern),
        )
        stmt = stmt.where(search_clause)
        count_stmt = count_stmt.where(search_clause)

    if event_type and event_type.strip():
        et = event_type.strip().lower()
        stmt = stmt.where(SecurityEvent.event_type == et)
        count_stmt = count_stmt.where(SecurityEvent.event_type == et)

    if outcome and outcome.strip():
        oc = outcome.strip().lower()
        stmt = stmt.where(SecurityEvent.outcome == oc)
        count_stmt = count_stmt.where(SecurityEvent.outcome == oc)

    if dataset_id is not None:
        stmt = stmt.where(SecurityEvent.dataset_id == dataset_id)
        count_stmt = count_stmt.where(SecurityEvent.dataset_id == dataset_id)

    stmt = stmt.order_by(SecurityEvent.event_timestamp.desc()).limit(limit).offset(offset)
    items = list((await db.execute(stmt)).scalars().all())
    total = int((await db.execute(count_stmt)).scalar_one())
    return items, total


async def list_import_history(db: AsyncSession, limit: int = 25) -> list[ImportedDataset]:
    """Return recent dataset import summaries."""
    stmt = select(ImportedDataset).order_by(ImportedDataset.created_at.desc()).limit(limit)
    return list((await db.execute(stmt)).scalars().all())
