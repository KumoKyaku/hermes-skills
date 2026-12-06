@echo off
rem UAC elevation entry point - double-click this, click "Yes" on the UAC prompt.
rem Adjust the ps1 path below to match where you placed FixWiFiPower.ps1
powershell -NoProfile -Command "Start-Process -FilePath powershell.exe -ArgumentList '-NoProfile -ExecutionPolicy Bypass -File \"C:\Users\Sun47\Desktop\FixWiFiPower.ps1\"' -Verb RunAs"
