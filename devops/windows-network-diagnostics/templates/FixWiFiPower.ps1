# Fix Intel AC 9462 WiFi periodic disconnects - run as Administrator
# Usage: pair with FixWiFiPower.bat (double-click -> UAC -> runs this as admin)
# Adjust $adapter / $classKey if the NIC instance number differs (check via:
#   Get-ChildItem 'HKLM:\SYSTEM\CurrentControlSet\Control\Class\{4d36e972-e325-11ce-bfc1-08002be10318}' | 
#     ForEach-Object { (Get-ItemProperty $_.PSPath -ErrorAction SilentlyContinue).DriverDesc })
$ErrorActionPreference = 'Continue'
$adapter = 'WLAN'
$classKey = 'HKLM:\SYSTEM\CurrentControlSet\Control\Class\{4d36e972-e325-11ce-bfc1-08002be10318}\0003'

Write-Host "=== Fixing Intel wireless power settings ===" -ForegroundColor Cyan

# 1. Disable "Allow the computer to turn off this device to save power" (add 0x100 bit: 16 -> 272)
try {
    Set-ItemProperty -Path $classKey -Name 'PnPCapabilities' -Value 272 -Type DWord -ErrorAction Stop
    Write-Host "[OK] PnPCapabilities = 272 (power-off disabled)" -ForegroundColor Green
} catch {
    Write-Host "[FAIL] PnPCapabilities: $($_.Exception.Message)" -ForegroundColor Red
}

# 2. Disable Selective Suspend
try {
    Set-ItemProperty -Path $classKey -Name 'EnableSelectiveSuspend' -Value '0' -Type String -ErrorAction Stop
    Write-Host "[OK] EnableSelectiveSuspend = 0 (selective suspend off)" -ForegroundColor Green
} catch {
    Write-Host "[FAIL] EnableSelectiveSuspend: $($_.Exception.Message)" -ForegroundColor Red
}

# 3. MIMO Power Save Mode: Auto SMPS -> No SMPS (value is REG_SZ in registry; use the cmdlet to write it correctly)
try {
    Set-NetAdapterAdvancedProperty -Name $adapter -RegistryKeyword 'MIMOPowerSaveMode' -RegistryValue 2 -ErrorAction Stop
    Write-Host "[OK] MIMO Power Save Mode = No SMPS" -ForegroundColor Green
} catch {
    Write-Host "[FAIL] MIMO Power Save Mode: $($_.Exception.Message)" -ForegroundColor Red
}

# 4. Restart WiFi adapter to apply (brief disconnect ~8s)
Write-Host ""
Write-Host "Restarting WLAN adapter (WiFi will drop for a few seconds)..." -ForegroundColor Yellow
try {
    Restart-NetAdapter -Name $adapter -Confirm:$false -ErrorAction Stop
    Start-Sleep -Seconds 10
    Write-Host "[OK] WLAN restarted" -ForegroundColor Green
} catch {
    Write-Host "[FAIL] Restart-NetAdapter: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host "If restart failed, manually toggle WiFi or reboot the PC."
}

# 5. Verify
Write-Host ""
Write-Host "=== Current IP ===" -ForegroundColor Cyan
Get-NetIPAddress -InterfaceAlias $adapter -AddressFamily IPv4 | Select-Object IPAddress, PrefixLength, PrefixOrigin | Format-Table -AutoSize
Test-Connection -ComputerName 192.168.1.1 -Count 2 -Quiet | ForEach-Object { Write-Host "Gateway reachable: $_" }
Write-Host ""
Write-Host "Done! If MIMO still shows 'Auto', check Device Manager manually." -ForegroundColor Green
Read-Host "Press Enter to close"
