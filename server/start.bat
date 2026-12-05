@echo off
rem Adventure Pack server launcher.
rem 1. Updates the pack with packwiz-installer (server mode).
rem 2. If the update changed a world-critical mod (Create, Sable, Aeronautics and their
rem    addons by default), zips the world into backups\ before the server touches it.
rem 3. Starts NeoForge.
rem
rem   start.bat          normal start
rem   start.bat backup   always back up the world before starting
rem
rem Latest version: https://github.com/benaiguy/adventure-modpack/blob/main/server/start.bat
setlocal
cd /d "%~dp0"

rem ===================== Settings =====================
if not defined PACK_URL set "PACK_URL=https://raw.githubusercontent.com/benaiguy/adventure-modpack/main/pack/pack.toml"
rem A change to any mod jar whose file name contains one of these words triggers a backup.
set "WATCH=create sable aeronautics simulated incursions"
rem 1 = back up when ANY mod jar changes, not just the ones above.
set "BACKUP_ON_ANY_CHANGE=0"
rem How many automatic backups to keep. Older ones are deleted.
if not defined KEEP_BACKUPS set "KEEP_BACKUPS=5"
rem ====================================================

set "STATE=.start-state"
if not exist "%STATE%" mkdir "%STATE%"
if not exist mods mkdir mods
if not exist backups mkdir backups

set "WORLD=world"
if exist server.properties for /f "tokens=1,* delims==" %%a in ('findstr /b /c:"level-name=" server.properties') do set "WORLD=%%b"

rem --- Mods before the update ---
dir /b /on mods\*.jar > "%STATE%\before.txt" 2>nul

echo Updating pack from %PACK_URL%
java -jar packwiz-installer-bootstrap.jar -g -s server "%PACK_URL%"
if errorlevel 1 echo WARNING: the pack update failed. Starting with the mods already installed.

rem --- Mods after the update ---
dir /b /on mods\*.jar > "%STATE%\after.txt" 2>nul

set "REASON="
if /i "%~1"=="backup" set "REASON=requested on the command line"
if defined REASON goto :decided

rem Lists the watched jars that were added, removed or renamed, and exits 1 if there are any.
powershell -NoProfile -Command "$w = '%WATCH%'.Split(' ', [StringSplitOptions]::RemoveEmptyEntries); $any = '%BACKUP_ON_ANY_CHANGE%' -eq '1'; function Pick($f) { @(Get-Content -LiteralPath $f -ErrorAction SilentlyContinue | Where-Object { $n = $_; $any -or @($w | Where-Object { $n -like ('*' + $_ + '*') }).Count -gt 0 }) }; $b = Pick '%STATE%\before.txt'; $a = Pick '%STATE%\after.txt'; $gone = @($b | Where-Object { $a -notcontains $_ }); $new = @($a | Where-Object { $b -notcontains $_ }); foreach ($x in $gone) { '  removed: ' + $x }; foreach ($x in $new) { '  new:     ' + $x }; if (($gone.Count + $new.Count) -gt 0) { exit 1 } else { exit 0 }"
if errorlevel 1 set "REASON=world-critical mods changed (listed above)"

:decided
if not defined REASON (
  echo No world-critical mod changes. Skipping backup.
  goto :start
)
if not exist "%WORLD%\level.dat" (
  echo No world yet at "%WORLD%". Nothing to back up.
  goto :start
)

echo.
echo Backing up the world: %REASON%
for /f %%t in ('powershell -NoProfile -Command "Get-Date -Format yyyy-MM-dd_HH-mm-ss"') do set "STAMP=%%t"
set "ZIP=backups\%WORLD%-%STAMP%.zip"
tar -a -c -f "%ZIP%" "%WORLD%"
if errorlevel 1 goto :backupfailed
echo Saved %ZIP%
powershell -NoProfile -Command "Get-ChildItem -Path 'backups' -Filter '%WORLD%-*.zip' | Sort-Object Name -Descending | Select-Object -Skip %KEEP_BACKUPS% | ForEach-Object { Write-Host ('Deleting old backup ' + $_.Name); Remove-Item -LiteralPath $_.FullName }"
echo.
goto :start

:backupfailed
echo.
echo ERROR: the world backup failed.
del "%ZIP%" >nul 2>&1
if defined NO_PAUSE exit /b 1
choice /m "Start the server anyway without a backup"
if errorlevel 2 exit /b 1

:start
if defined NO_PAUSE (
  call run.bat nogui
  exit /b
)
call run.bat nogui
pause
