---
name: windows-system-diagnostics
description: "Diagnose Windows system performance and recommend optimizations — CPU, memory, disk, startup items, services, temp files. Provides actionable suggestions tailored to the user's actual resource usage."
version: 1.0.0
author: 阿库娅 💧
tags: [windows, diagnostics, performance, optimization, disk-cleanup, startup]
---

# Windows System Diagnostics

当用户说"电脑卡"、"看看还有什么可优化的"、"帮我看看电脑状态"时，运行此技能对 Windows 系统进行全面体检并给出优化建议。

## System Check Script

Write this to a `.ps1` file and execute via `powershell.exe -ExecutionPolicy Bypass -File "C:\Users\<user>\<script>.ps1"`:

```powershell
# System Diagnostics — PowerShell script
# Run via: powershell -ExecutionPolicy Bypass -File "path\to\script.ps1"

Write-Host "===== CPU ====="
$cpu = (Get-CimInstance Win32_Processor | Measure-Object -Property LoadPercentage -Average).Average
Write-Host "CPU Usage: ${cpu}%"

Write-Host "`n===== Memory ====="
$os = Get-CimInstance Win32_OperatingSystem
$totalGB = [math]::Round($os.TotalVisibleMemorySize / 1024 / 1024, 1)
$freeGB = [math]::Round($os.FreePhysicalMemory / 1024 / 1024, 1)
$usedGB = [math]::Round(($os.TotalVisibleMemorySize - $os.FreePhysicalMemory) / 1024 / 1024, 1)
$percent = [math]::Round(($os.TotalVisibleMemorySize - $os.FreePhysicalMemory) / $os.TotalVisibleMemorySize * 100, 1)
Write-Host "Total: ${totalGB}GB  Used: ${usedGB}GB  Free: ${freeGB}GB  (${percent}%)"

Write-Host "`n===== Disk ====="
Get-CimInstance Win32_LogicalDisk | Where-Object { $_.DriveType -eq 3 } | ForEach-Object {
    $p = [math]::Round($_.Size/1GB, 0)
    $u = [math]::Round(($_.Size - $_.FreeSpace)/1GB, 0)
    $f = [math]::Round($_.FreeSpace/1GB, 0)
    $r = [math]::Round(($_.Size - $_.FreeSpace)/$_.Size*100, 0)
    $warn = if ($r -gt 80) { " ⚠️" } else { "" }
    Write-Host "$($_.DeviceID)  $p GB  Used $u GB  Free $f GB  ${r}%${warn}"
}

Write-Host "`n===== RAM Top 10 Processes ====="
Get-Process | Sort-Object WorkingSet64 -Descending | Select-Object -First 10 -Property `
    @{N="Process";E={$_.Name}},
    @{N="Mem(MB)";E={[math]::Round($_.WorkingSet64/1MB,1)}}

Write-Host "`n===== Uptime ====="
$boot = (Get-CimInstance Win32_OperatingSystem).LastBootUpTime
$uptime = (Get-Date) - $boot
Write-Host "Last boot: $boot"
Write-Host "Uptime: $($uptime.Days)d $($uptime.Hours)h $($uptime.Minutes)m"
```

## Startup Items (开机自启)

Check via:
```powershell
Get-CimInstance Win32_StartupCommand | Select-Object Name, Command | Format-Table -AutoSize -Wrap
```

## Third-Party Running Services

Filter out known Windows/MS services; focus on user-installed services:
```powershell
Get-Service | Where-Object { $_.Status -eq 'Running' } | Select-Object DisplayName, Name, StartType | Sort-Object DisplayName
```

Known third-party services to watch for:
- **AOMEI Backupper** — backup scheduler, disable if not actively using
- **NVIDIA Container** — GPU services, keep if gaming/rendering
- **Intel** — 6-8 Intel services for ME/wireless/storage. Only `IAStorDataMgrSvc` (Rapid Storage) is essential for disk performance.
- **ClickToRunSvc** — Office background updater. Can set to Manual.
- **ssh-agent / sshd** — OpenSSH. Only if actively SSH-ing.

## Temp File Cleanup

```powershell
$tempSize = (Get-ChildItem "$env:TEMP" -Recurse -ErrorAction SilentlyContinue | Measure-Object -Property Length -Sum).Sum
Write-Host ("Temp total: {0:N2} GB" -f ($tempSize/1GB))
```

To clean: `Start-Process cleanmgr.exe` (Disk Cleanup tool), or write a cleanup script.

## Large File Detection on a Specific Drive

```powershell
Get-ChildItem "E:\" -Recurse -ErrorAction SilentlyContinue | 
    Where-Object { -not $_.PSIsContainer -and $_.Length -gt 100MB } | 
    Sort-Object Length -Descending | 
    Select-Object -First 20 FullName, @{N="Size(GB)";E={[math]::Round($_.Length/1GB,2)}}
```

## Optimization Recommendations

### Category Thresholds

| Resource | Good | Warning | Critical |
|----------|------|---------|----------|
| CPU usage (idle) | <20% | 20-50% | >50% |
| Memory usage | <70% | 70-85% | >85% |
| C: drive free | >30% | 15-30% | <15% |
| Any drive | <80% | 80-90% | >90% |
| Temp folder | <2GB | 2-5GB | >5GB |
| Uptime | <7 days | 7-30 days | >30 days |

### Common Recommendations

1. **Full disks** → find largest files/folders, suggest moving to another drive or deleting
2. **High memory usage** → check process list for leaks (Chrome tabs, Electron apps)
3. **Startup bloat** → suggest disabling non-essential startup items
4. **Temp files** → suggest Disk Cleanup (cleanmgr.exe) or manual deletion
5. **Long uptime** → suggest reboot (accumulated memory fragmentation)
6. **Third-party services** → suggest setting non-essential services to Manual

## Presentation

Present results to the user as a formatted table — not raw PowerShell output. Mark problem areas with ⚠️ emoji and provide 2-4 specific actionable suggestions. Let the user choose which to act on.

## Pitfalls

- **git-bash + PowerShell**: Write `.ps1` files with `write_file` and run via `powershell.exe -ExecutionPolicy Bypass -File "C:\...\script.ps1"`. Do NOT inline long PowerShell commands in `terminal()` — `$_`, `$env:`, and subexpressions (`$(...)`) get mangled by MSYS shell expansion.
- **path quoting**: Always pass Windows paths in double quotes from git-bash: `-File "C:\Users\<user>\script.ps1"`.
- **Encoding**: PowerShell output may have garbled Chinese characters (mojibake) when piped through git-bash. This is cosmetic — the data is correct on disk. Present the key findings in your own formatted summary, not raw PS output.
- **`wmic` deprecation**: `wmic` is deprecated in recent Windows 10/11 builds. Use `Get-CimInstance` in PowerShell instead.
- **du -sh is near-useless on Windows**: git-bash's du is extremely slow for recursive scans on NTFS (times out on AppData, node_modules, hermes cache, etc.). Use PowerShell with targeted path checks instead.
- **PS1 encoding**: Do NOT include Chinese characters in .ps1 file contents written via write_file. The encoding gets mangled, causing PowerShell parser errors. Use only ASCII in .ps1 files.
- **Disk Analysis**: Scanning entire drives recursively can be very slow. Limit to top-level folders or check specific known space-hog paths first (temp, pip cache, browser cache, hermes audio_cache), then drill down only on the biggest ones.
