---
name: windows-application-removal
description: "Completely remove an application from Windows: find all traces — data directories, startup entries, global packages, services, backups. Write a verified removal plan before touching anything."
version: 1.0.0
author: Hermes Agent (learned from session)
tags: [windows, cleanup, uninstall, startup, forensics]
---

# Windows Application Removal

Completely purge an application from a Windows system. Use this when the user
says "remove app X completely" or "find all traces of old tool Y and clean up".

## Discovery Phase

Search ALL of these locations before acting:

### 1. Data Directories

```bash
# Application config/data in user home
find /c/Users/<user> -maxdepth 3 -name "*<appname>*" -type d 2>/dev/null

# Also check alternate names / abbreviations
find /c/Users/<user> -maxdepth 4 -iname "*<shortname>*" -type d 2>/dev/null

# Check AppData (Roaming and Local)
ls -la /c/Users/<user>/AppData/Roaming/ | grep -i <appname>
ls -la /c/Users/<user>/AppData/Local/ | grep -i <appname>
```

### 2. Startup Entries (check ALL — apps often use more than one)

```bash
# (a) Task Scheduler (schtasks) — most common for Node.js/CLI tools
powershell -Command "Get-ScheduledTask | Where-Object { $_.TaskName -like '*<appname>*' } | Select-Object TaskName,State,TaskPath | Format-List"

# (b) Registry Run keys
reg query "HKCU\Software\Microsoft\Windows\CurrentVersion\Run" 2>/dev/null | grep -i <appname>
reg query "HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Run" 2>/dev/null | grep -i <appname>
reg query "HKCU\Software\Microsoft\Windows\CurrentVersion\RunOnce" 2>/dev/null | grep -i <appname>

# (c) Startup Folder (user-specific)
ls -la "/c/Users/<user>/AppData/Roaming/Microsoft/Windows/Start Menu/Programs/Startup/" | grep -i <appname>

# (d) Startup Folder (all users)
ls -la "/c/ProgramData/Microsoft/Windows/Start Menu/Programs/StartUp/" 2>/dev/null | grep -i <appname>

# (e) Windows Services
sc query state=all 2>/dev/null | grep -i <appname>
```

### 3. Global Packages

```bash
# npm global
ls /c/Users/<user>/AppData/Local/npm-global/node_modules/ 2>/dev/null | grep -i <appname>

# pip user-site
pip list --user 2>/dev/null | grep -i <appname>

# Chocolatey
choco list --local-only 2>/dev/null | grep -i <appname>
```

### 4. Backup Copies / Archives

```bash
# OneDrive backups
find /c/Users/<user>/OneDrive -maxdepth 3 -iname "*<appname>*" 2>/dev/null

# Generic backup patterns
find /c/Users/<user> -maxdepth 4 -iname "*<appname>*backup*" -o -iname "*backup*<appname>*" 2>/dev/null
```

## Removal Phase

### Remove Startup Entries

| Mechanism | Command |
|-----------|---------|
| Task Scheduler | `Unregister-ScheduledTask -TaskName "<exact name>" -Confirm:$false` (needs admin) |
| Registry Run | `reg delete "HKCU\Software\Microsoft\Windows\CurrentVersion\Run" /v <name> /f` |
| Startup Folder | `rm "/c/Users/<user>/AppData/Roaming/.../<shortcut>"` |
| Service | `sc delete <service_name>` (needs admin) |

**Important**: Use PowerShell script files (`.ps1`) for commands that use `$`
in PowerShell — MSYS/git-bash expands `$` before the command reaches
PowerShell. Write a temp `.ps1` file with `write_file`, then run with
`powershell -File "C:\...\script.ps1"`.

### Remove Data Directories

```bash
rm -rf /c/Users/<user>/.<appname>/
rm -rf /c/Users/<user>/.<appname>-dev/
```

### Remove Global Packages

```bash
npm uninstall -g <package-name>
pip uninstall <package-name> -y
```

## Pitfalls

- **schtasks in git-bash**: Double backslash `\\TaskName` or forward slash
  `//TaskName` does NOT work for Windows paths in MSYS. Use PowerShell via
  `Unregister-ScheduledTask` or a `.ps1` script file instead.
- **Admin required**: Task Scheduler removal, service deletion, and HKLM
  registry edits need **administrator privileges**. The user must right-click
  PowerShell/Terminal → Run as Administrator for these operations.
- **PowerShell `$_` in git-bash**: Always wrap PowerShell commands with `$` in
  script files, not inline in `terminal()` — MSYS expands `$_` before
  PowerShell sees it, causing `Where-Object` failures.
- **Read .env file secrets**: Use `powershell` to read raw bytes from .env
  when verifying secrets — terminal grep/echo may truncate long values
  (the file is correct but the display lies).
- **Batch file encoding on Chinese Windows**: Writing `.bat` files with
  `write_file` produces UTF-8 without BOM. Windows cmd.exe on Chinese systems
  reads them as GBK (ANSI), causing Chinese characters mojibake. Two fixes:
  1. Add `chcp 65001 >nul` as the first line to switch to UTF-8 codepage
  2. Use English-only text in batch files to avoid encoding issues entirely
  For simple admin operations, write a `.ps1` script and tell the user to
  right-click → "Run with PowerShell" instead.
- **`.ps1` Chinese literals on Chinese Windows**: Same GBK/UTF-8 mismatch
  applies to PowerShell script files read without BOM. If a script needs a
  Chinese path/key name, construct it from codepoints instead of a literal:
  `$dirName = '360' + [string][char]0x538B + [string][char]0x7F29` (360压缩).
  Symptom: Test-Path returns False for a path that visibly exists; the
  elevated process logs "not present" while user-level enumeration finds it.
- **User-level (HKCU) file associations override HKLM**: To redirect a file
  type without admin rights, delete the UserChoice key
  (`HKCU\...\Explorer\FileExts\.ext\UserChoice` — it has hash protection and
  can't be rewritten, only removed) and create the mapping under
  `HKCU\Software\Classes\.ext` (default = ProgID) plus a ProgID definition
  under `HKCU\Software\Classes\<ProgID>\shell\open\command`. User-level wins
  over `HKLM\SOFTWARE\Classes`. Clean `OpenWithProgids` values too.
- **Registry keys with control characters**: Some shell extensions (360Zip)
  register context-menu keys named `\x01\x01` + name. Enumerate with
  `[Microsoft.Win32.Registry]::ClassesRoot.OpenSubKey(...).GetSubKeyNames()`
  and match with `EndsWith('360Zip')` instead of literal paths.
- **UAC elevation from a non-admin agent session**: Use
  `Start-Process powershell -Verb RunAs -ArgumentList ...` to trigger the UAC
  prompt (user clicks Yes). The elevated process runs as admin; have it write
  a log file (e.g. `Out-File`) so the non-elevated session can verify what
  happened — elevated stdout is not visible. `whoami`/`net session` check:
  if user is not in Administrators group, UAC will ask for admin credentials.
- **DLL locked by explorer**: Shell-extension DLLs (context menu handlers)
  stay locked by explorer.exe. Restart explorer (`Stop-Process -Name explorer
  -Force` + `Start-Process explorer`) from the elevated script, then delete.
  Note: this briefly flashes the desktop / closes open Explorer windows.

## Verification

After cleanup:
```bash
# Verify no data remains
ls -la /c/Users/<user>/.<appname>/ 2>&1 | grep -q "No such file" && echo "CLEAN"

# Verify no startup entry
powershell -Command "Get-ScheduledTask -TaskName '<name>' -ErrorAction SilentlyContinue | Select-Object TaskName"

# Verify no process running
tasklist /FI "IMAGENAME eq <appname>*" 2>&1 | grep <appname> || echo "NO_PROCESS"
```

## Related

- `references/openclaw-example.md` — Worked example: finding all OpenClaw
  traces (data dirs, Task Scheduler startup, npm global module, OneDrive
  backups, and migrating Feishu config before cleanup).
