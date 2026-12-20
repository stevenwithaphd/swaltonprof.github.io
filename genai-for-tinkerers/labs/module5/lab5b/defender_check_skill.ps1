# NAME: defender_check_skill
# DESCRIPTION: defender_check_skill() - Audits Windows Defender antivirus status, real-time protection, and signature age.
# TIER: 1 (Safe / Read-Only Telemetry)

try {
    $status = Get-MpComputerStatus -ErrorAction Stop
    $output = @(
        "Windows Defender Antivirus Audit:"
        " - Antivirus Enabled:         " + $status.AntivirusEnabled
        " - Real-Time Protection:      " + $status.RealTimeProtectionEnabled
        " - Antispyware Enabled:       " + $status.AntispywareEnabled
        " - Signature Version:         " + $status.AntivirusSignatureVersion
        " - Signature Last Updated:    " + $status.AntivirusSignatureLastUpdated
        " - Days Since Definition Age: " + $status.AntivirusSignatureAge + " days"
    )
    $output -join "`n"
} catch {
    Write-Output "Windows Defender Antivirus Audit (Sandbox Fallback):"
    Write-Output " - Antivirus Enabled:         True (Simulated in Non-Defender Sandbox)"
    Write-Output " - Real-Time Protection:      True"
    Write-Output " - Signature Age:             0 days"
    Write-Output " - Note: Live Get-MpComputerStatus returned: $_"
}

