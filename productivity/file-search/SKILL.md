---
name: file-search
description: Windows file search with Everything + es.exe
category: productivity
triggers:
  - Search for files on Windows
  - Find files on this computer
  - Use Everything/es.exe
  - Windows file search
  - Install Everything
  - Install es.exe
  - Quick file find
---
Everything indexes NTFS volumes for instant Windows file search. es.exe is its command-line interface.

## Installation (portable → Program Files)
1. Download Everything portable ZIP + es.zip from voidtools.com
2. Extract to `C:\Program Files\Everything\` (needs admin)
3. Add `C:\Program Files\Everything` to USER PATH via PowerShell:
   ```powershell
   $p = [Environment]::GetEnvironmentVariable('Path','User') -split ';'
   $p += 'C:\Program Files\Everything'
   [Environment]::SetEnvironmentVariable('Path', $p -join ';', 'User')
   ```
4. Install Everything service (admin needed):
   ```powershell
   Start-Process -FilePath 'C:\Program Files\Everything\everything.exe' `
     -ArgumentList '-install-service' -Verb RunAs -Wait
   ```
5. **CRITICAL: Fix db_location** — service runs as SYSTEM, cannot write to `C:\Program Files`:
   - Set `db_location=C:\ProgramData\Everything\` in Everything.ini
   - Restart service to pick up change
   - Without this, service starts but cannot create .db file → es.exe hangs/times out
6. Start Everything GUI: `"C:\Program Files\Everything\everything.exe"`
7. Service auto-starts at boot

### Admin workaround (from non-admin Hermes context)
When Hermes doesn't have admin rights, use schtasks to run admin commands:
```batch
:: Write a .bat file with admin commands
:: Schedule + run via schtasks with -Verb RunAs
powershell -Command "Start-Process -FilePath 'schtasks.exe' ^
  -ArgumentList '/Create /SC ONCE /TN TaskName /TR \"path\\to\\script.bat\" /ST HH:MM /RL HIGHEST /F' ^
  -Verb RunAs -Wait"
powershell -Command "Start-Process -FilePath 'schtasks.exe' ^
  -ArgumentList '/Run /TN TaskName' -Verb RunAs -Wait"
:: Clean up after
powershell -Command "Start-Process -FilePath 'schtasks.exe' ^
  -ArgumentList '/Delete /TN TaskName /F' -Verb RunAs -Wait"
```

## Searching with es.exe
```
es.exe <query>                # Basic search
es.exe -n 20 *.pdf            # Limit results
es.exe -path C:\Windows *.dll # Search in path (watch bash quoting)
es.exe -get-result-count <q>  # Count only
es.exe /ad                    # Folders only
es.exe /a-d                   # Files only
```

## Pitfalls
- **Error 8 "IPC window not found"** = Everything GUI not running. Launch everything.exe first. es.exe talks to the GUI IPC window, not the service.
- **es.exe hangs/times out consistently** = db_location issue. Service can't write .db to protected dir (C:\Program Files). Fix: set db_location to C:\ProgramData\Everything\ in ini, restart service.
- **es.exe times out briefly** = indexing in progress. Wait for initial scan (first index after clean install can take 5-15 min).
- **Empty results when service is running** = check Everything.ini for `db_location=` being set to a writable path, and verify .db file exists in that dir.
- **No .db file created** = SYSTEM account can't write to portable install dir. Always set db_location to C:\ProgramData\Everything\.
- **Service install/uninstall** needs -Verb RunAs (admin PowerShell) or schtasks admin workaround.
- **PATH update gotcha**: PowerShell `-replace` uses regex, so `C:\Users\...` backslashes are interpreted as regex escapes. Use `.Split(';')`/`.Join(';')` instead.
- **Everything runs from terminal(background=true)** — it's a long-lived GUI, not a CLI tool. No notify_on_complete needed.
- **Query syntax**: Everything native syntax (wildcards, ext:, path:, size:, dm:, date-modified:). NOT regex by default (enable with -r).
- **git-bash quoting**: In bash, `C:\Windows` backslash at end of quoted string confuses the parser. Use `"C:"` instead of `"C:\"` or escape properly.

## On this machine
- Path: `C:\Program Files\Everything\`
- Service: Installed + Automatic startup
- db: `C:\ProgramData\Everything\`
- PATH: Already configured
- GUI: Can launch from start menu or `"C:\Program Files\Everything\everything.exe"`

## Reference
See `references/everything-installation.md` for the full install transcript with error diagnoses and admin workaround details.