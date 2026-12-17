"""CSV/JSON parsing, schema mapping, timestamp normalization, and SHA-256 deduplication."""

import csv
from dataclasses import dataclass, field
from datetime import datetime, timezone
import hashlib
import io
import ipaddress
import json
from typing import Any

MAX_INVALID_SAMPLES = 25


@dataclass
class NormalizedEventRow:
    """Validated and normalized security event ready for DB persistence."""

    event_timestamp: datetime
    event_type: str
    outcome: str
    username: str
    email: str | None
    department: str | None
    privilege_tier: str
    device_fingerprint: str | None
    os_name: str | None
    browser: str | None
    is_managed_device: bool
    ip: str | None
    country: str | None
    city: str | None
    latitude: float | None
    longitude: float | None
    is_vpn_or_tor: bool
    resource_name: str | None
    resource_category: str
    resource_sensitivity: str
    source_system: str
    raw_hash: str
    normalized_details: dict[str, Any] = field(default_factory=dict)


@dataclass
class ParsedDatasetResult:
    """Outcome of parsing and validating an uploaded CSV or JSON payload."""

    file_format: str
    file_sha256: str
    total_rows: int
    valid_rows: list[NormalizedEventRow]
    batch_duplicate_count: int
    invalid_rows: list[dict[str, Any]]


def _pick(row: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        if key in row and row[key] not in (None, ""):
            return row[key]
    return None


def _parse_bool(val: Any, default: bool = False) -> bool:
    if isinstance(val, bool):
        return val
    if val is None:
        return default
    text = str(val).strip().lower()
    if text in {"1", "true", "yes", "y"}:
        return True
    if text in {"0", "false", "no", "n"}:
        return False
    return default


def _parse_float(val: Any) -> float | None:
    if val in (None, ""):
        return None
    try:
        return float(val)
    except (TypeError, ValueError):
        return None


def _parse_timestamp(raw: Any) -> datetime:
    if raw is None or str(raw).strip() == "":
        raise ValueError("Missing event timestamp")
    text = str(raw).strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    dt = datetime.fromisoformat(text)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _normalize_outcome(raw: Any) -> str:
    val = str(raw or "").strip().lower()
    if val in {"success", "succeeded", "allow", "allowed", "ok", "passed"}:
        return "success"
    if val in {"failure", "failed", "fail", "deny", "denied", "error"}:
        return "failure"
    if val in {"blocked", "block", "quarantined"}:
        return "blocked"
    if not val:
        raise ValueError("Missing event outcome")
    return val[:32]


def _normalize_row(raw: dict[str, Any]) -> NormalizedEventRow:
    lowered = {str(k).strip().lower(): v for k, v in raw.items() if k is not None}

    ts = _parse_timestamp(_pick(lowered, "timestamp", "event_timestamp", "occurred_at", "time"))
    username_raw = _pick(lowered, "username", "account", "user", "actor")
    if not username_raw or not str(username_raw).strip():
        raise ValueError("Missing username/account")
    username = str(username_raw).strip().lower()[:128]

    event_type_raw = _pick(lowered, "event_type", "action", "event", "type")
    if not event_type_raw or not str(event_type_raw).strip():
        raise ValueError("Missing event_type")
    event_type = str(event_type_raw).strip().lower().replace(" ", "_")[:64]

    outcome = _normalize_outcome(_pick(lowered, "outcome", "status", "result"))

    ip_raw = _pick(lowered, "ip", "ip_address", "source_ip", "src_ip")
    ip_str: str | None = None
    if ip_raw is not None and str(ip_raw).strip() != "":
        ip_obj = ipaddress.ip_address(str(ip_raw).strip())
        ip_str = str(ip_obj)

    device_raw = _pick(lowered, "device_fingerprint", "device_id", "device")
    device_fp = str(device_raw).strip()[:128] if device_raw else None

    resource_raw = _pick(lowered, "resource", "resource_name", "target_resource", "target")
    resource_name = str(resource_raw).strip()[:255] if resource_raw else None

    privilege_tier = str(_pick(lowered, "privilege_tier", "tier") or "standard").strip().lower()
    if privilege_tier not in {"standard", "privileged", "service"}:
        privilege_tier = "standard"

    resource_sensitivity = str(
        _pick(lowered, "resource_sensitivity", "sensitivity_level") or "medium"
    ).strip().lower()
    if resource_sensitivity not in {"low", "medium", "high", "critical"}:
        resource_sensitivity = "medium"

    canonical_hash_input = json.dumps(
        {
            "ts": ts.isoformat(),
            "user": username,
            "type": event_type,
            "outcome": outcome,
            "ip": ip_str,
            "device": device_fp,
            "resource": resource_name,
        },
        sort_keys=True,
    )
    raw_hash = hashlib.sha256(canonical_hash_input.encode("utf-8")).hexdigest()

    known_keys = {
        "timestamp",
        "event_timestamp",
        "occurred_at",
        "time",
        "username",
        "account",
        "user",
        "actor",
        "email",
        "department",
        "privilege_tier",
        "tier",
        "event_type",
        "action",
        "event",
        "type",
        "outcome",
        "status",
        "result",
        "ip",
        "ip_address",
        "source_ip",
        "src_ip",
        "country",
        "city",
        "latitude",
        "lat",
        "longitude",
        "lon",
        "is_vpn",
        "is_vpn_or_tor",
        "device_fingerprint",
        "device_id",
        "device",
        "os",
        "os_name",
        "browser",
        "is_managed",
        "is_managed_device",
        "resource",
        "resource_name",
        "target_resource",
        "target",
        "resource_category",
        "resource_sensitivity",
        "sensitivity_level",
        "source_system",
    }
    extra_details = {
        k: str(v)[:500]
        for k, v in lowered.items()
        if k not in known_keys and v not in (None, "")
    }

    return NormalizedEventRow(
        event_timestamp=ts,
        event_type=event_type,
        outcome=outcome,
        username=username,
        email=str(_pick(lowered, "email")).strip()[:255] if _pick(lowered, "email") else None,
        department=(
            str(_pick(lowered, "department")).strip()[:128]
            if _pick(lowered, "department")
            else None
        ),
        privilege_tier=privilege_tier,
        device_fingerprint=device_fp,
        os_name=str(_pick(lowered, "os_name", "os")).strip()[:64]
        if _pick(lowered, "os_name", "os")
        else None,
        browser=str(_pick(lowered, "browser")).strip()[:64]
        if _pick(lowered, "browser")
        else None,
        is_managed_device=_parse_bool(_pick(lowered, "is_managed_device", "is_managed"), False),
        ip=ip_str,
        country=str(_pick(lowered, "country")).strip()[:64]
        if _pick(lowered, "country")
        else None,
        city=str(_pick(lowered, "city")).strip()[:128] if _pick(lowered, "city") else None,
        latitude=_parse_float(_pick(lowered, "latitude", "lat")),
        longitude=_parse_float(_pick(lowered, "longitude", "lon")),
        is_vpn_or_tor=_parse_bool(_pick(lowered, "is_vpn_or_tor", "is_vpn"), False),
        resource_name=resource_name,
        resource_category=str(_pick(lowered, "resource_category") or "application").strip()[:64],
        resource_sensitivity=resource_sensitivity,
        source_system=str(_pick(lowered, "source_system") or "identity_provider").strip()[:64],
        raw_hash=raw_hash,
        normalized_details=extra_details,
    )


def parse_event_bytes(filename: str, content: bytes) -> ParsedDatasetResult:
    """Parse and validate CSV or JSON bytes into normalized rows."""
    lower_name = filename.lower()
    if lower_name.endswith(".csv"):
        file_format = "csv"
    elif lower_name.endswith(".json"):
        file_format = "json"
    else:
        raise ValueError("Unsupported file extension. Only .csv and .json files are accepted.")

    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError("File must be UTF-8 encoded.") from exc

    file_sha256 = hashlib.sha256(content).hexdigest()
    raw_rows: list[dict[str, Any]] = []

    if file_format == "csv":
        reader = csv.DictReader(io.StringIO(text))
        if not reader.fieldnames:
            raise ValueError("CSV file is missing a header row.")
        for row in reader:
            raw_rows.append(dict(row))
    else:
        stripped = text.strip()
        if not stripped:
            raise ValueError("JSON file is empty.")
        try:
            parsed = json.loads(stripped)
            if isinstance(parsed, dict) and isinstance(parsed.get("events"), list):
                raw_rows = [item for item in parsed["events"] if isinstance(item, dict)]
            elif isinstance(parsed, list):
                raw_rows = [item for item in parsed if isinstance(item, dict)]
            else:
                raise ValueError("JSON must be an array of event objects or {\"events\": [...]}.")
        except json.JSONDecodeError:
            # Support NDJSON fallback
            for line in stripped.splitlines():
                line_s = line.strip()
                if not line_s:
                    continue
                obj = json.loads(line_s)
                if not isinstance(obj, dict):
                    raise ValueError("NDJSON lines must be JSON objects.")
                raw_rows.append(obj)

    valid_rows: list[NormalizedEventRow] = []
    invalid_rows: list[dict[str, Any]] = []
    seen_hashes: set[str] = set()
    batch_duplicates = 0

    for idx, raw in enumerate(raw_rows, start=1):
        try:
            normalized = _normalize_row(raw)
        except Exception as exc:
            if len(invalid_rows) < MAX_INVALID_SAMPLES:
                invalid_rows.append(
                    {
                        "row_number": idx,
                        "reason": str(exc),
                        "raw_preview": json.dumps(raw, default=str)[:200],
                    }
                )
            else:
                invalid_rows.append({"row_number": idx, "reason": str(exc), "raw_preview": ""})
            continue

        if normalized.raw_hash in seen_hashes:
            batch_duplicates += 1
            continue
        seen_hashes.add(normalized.raw_hash)
        valid_rows.append(normalized)

    return ParsedDatasetResult(
        file_format=file_format,
        file_sha256=file_sha256,
        total_rows=len(raw_rows),
        valid_rows=valid_rows,
        batch_duplicate_count=batch_duplicates,
        invalid_rows=invalid_rows,
    )
