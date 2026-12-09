# festival-vj one-time setup for Windows (ASUS ExpertBook / Intel graphics). Free tools only.
# Run in PowerShell from the repo folder:
#   powershell -ExecutionPolicy Bypass -File vj\setup-windows.ps1
$ErrorActionPreference = "Stop"
function Have($cmd) { [bool](Get-Command $cmd -ErrorAction SilentlyContinue) }

Write-Host "1/4  Node.js LTS" -ForegroundColor Yellow
if (-not (Have node)) { winget install --id OpenJS.NodeJS.LTS -e --accept-source-agreements --accept-package-agreements }

Write-Host "2/4  FFmpeg (full build, includes libx264 + HAP)" -ForegroundColor Yellow
if (-not (Have ffmpeg)) { winget install --id Gyan.FFmpeg -e --accept-source-agreements --accept-package-agreements }

# winget updates PATH for new terminals only. Refresh it for this one.
$env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User")

Write-Host "3/4  npm install (Playwright library; renders through Microsoft Edge, already on Windows)" -ForegroundColor Yellow
Set-Location (Split-Path $PSScriptRoot -Parent)
npm install
# Optional fallback browser if Edge ever fails:  npx playwright install chromium

Write-Host "4/4  Health check" -ForegroundColor Yellow
node .claude/skills/festival-vj/scripts/vj.js doctor

Write-Host "`nReady. Put your image in vj\input\ and run:" -ForegroundColor Green
Write-Host "  node .claude/skills/festival-vj/scripts/vj.js render --look 01-deep-groove --image vj/input/YOUR_IMAGE.jpg"
