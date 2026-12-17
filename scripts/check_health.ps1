param(
    [string]$HealthUrl = "http://127.0.0.1:8000/api/v1/health"
)

try {
    $resp = Invoke-RestMethod -Uri $HealthUrl -Method Get -TimeoutSec 5
    Write-Host "ShadowTrace Status: $($resp.status.ToUpper()) (v$($resp.version))" -ForegroundColor Cyan
    $resp.subsystems.PSObject.Properties | ForEach-Object {
        $sub = $_.Value
        Write-Host (" - {0,-12} : {1,-12} | {2}" -f $sub.name, $sub.status, $sub.detail)
    }
} catch {
    Write-Host "Health check failed: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
}
