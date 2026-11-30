# Cinematic Editor + Cine Studio installer for Windows 10/11. Safe to re-run: it only adds what is missing.
#   1. FFmpeg (winget: Gyan.FFmpeg)   2. Python 3.12 venv in %USERPROFILE%\.cine\venv with the analysis libraries
#   3. the skill into %USERPROFILE%\.claude\skills\cinematic-editor (so Claude Code can use it)   4. verified tool/hardware check
$ErrorActionPreference = "Continue"
$Src  = Split-Path -Parent $MyInvocation.MyCommand.Path
$H    = $env:USERPROFILE
$Venv = Join-Path $H ".cine\venv"
$Dest = Join-Path $H ".claude\skills\cinematic-editor"
function Say($m) { Write-Host ""; Write-Host $m -ForegroundColor Yellow }
function Refresh-Path {
  $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User") + ";" + (Join-Path $env:LOCALAPPDATA "Microsoft\WinGet\Links")
}
function Need-Winget {
  if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
    Write-Host "winget is missing. Install 'App Installer' from the Microsoft Store, then run this again." -ForegroundColor Red; exit 1 }
}

Say "1/4 FFmpeg"
Refresh-Path
if (-not (Get-Command ffmpeg -ErrorAction SilentlyContinue)) {
  Need-Winget
  winget install --id Gyan.FFmpeg -e --accept-source-agreements --accept-package-agreements
  Refresh-Path
}
if (-not (Get-Command ffmpeg -ErrorAction SilentlyContinue)) { Write-Host "FFmpeg still not found. Close this window, open a new one and run again." -ForegroundColor Red; exit 1 }
(& ffmpeg -version | Select-Object -First 1)

Say "2/4 Python environment"
$PyExe = $null
foreach ($v in @("3.12", "3.11", "3.10")) {
  $out = & py "-$v" -c "import sys; print(sys.executable)" 2>$null
  if ($LASTEXITCODE -eq 0 -and $out) { $PyExe = $out.Trim(); break }
}
if (-not $PyExe) {
  Need-Winget
  winget install --id Python.Python.3.12 -e --accept-source-agreements --accept-package-agreements
  Refresh-Path
  $out = & py -3.12 -c "import sys; print(sys.executable)" 2>$null
  if ($LASTEXITCODE -eq 0 -and $out) { $PyExe = $out.Trim() }
}
if (-not $PyExe) { Write-Host "Python 3.12 not found after install. Close this window, open a new one and run again." -ForegroundColor Red; exit 1 }
Write-Host "using $PyExe"
$P = Join-Path $Venv "Scripts\python.exe"
if (-not (Test-Path $P)) { & $PyExe -m venv $Venv }
& $P -m pip install -q --upgrade pip
& $P -m pip install -q numpy scipy opencv-python-headless soundfile librosa faster-whisper
if ($LASTEXITCODE -ne 0) { Write-Host "Python packages failed to install (see above)." -ForegroundColor Red; exit 1 }
& $P -m pip install -q mediapipe
if ($LASTEXITCODE -ne 0) { Write-Host "note: MediaPipe unavailable; shot sizes / person matte disabled, everything else works" }

Say "3/4 Install the skill for Claude Code"
New-Item -ItemType Directory -Force (Join-Path $H ".claude\skills") | Out-Null
if ((Resolve-Path $Src).Path -ne $Dest) {
  robocopy $Src $Dest /MIR /XD __pycache__ styles /NFL /NDL /NJH /NJS /NP | Out-Null   # robocopy: exit codes below 8 mean success
  if ($LASTEXITCODE -ge 8) { Write-Host "copying the skill failed (robocopy $LASTEXITCODE)" -ForegroundColor Red; exit 1 }
}
Write-Host "installed: $Dest"

Say "4/4 Verify tools and hardware (real test encodes)"
$Proj = Join-Path $H "CineProjects\Studio"
New-Item -ItemType Directory -Force $Proj | Out-Null
$env:PYTHONUTF8 = "1"
& $P (Join-Path $Dest "scripts\ingest.py") doctor --project $Proj
Say "Done. Cine Studio starts with 'Cine Studio.bat' (double-click)."
exit 0
