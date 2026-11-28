<#
  WhoPass derleme betiği (Windows).
    .\build.ps1                 # klasörlü derleme + kurulum dosyası (Inno Setup varsa)
    .\build.ps1 -OneFile        # tek dosya, taşınabilir WhoPass.exe
    .\build.ps1 -NoInstaller    # kurulum dosyasını atla
  Çıktılar: dist\WhoPass\WhoPass.exe, dist\WhoPass.exe (-OneFile), installer\WhoPass-Setup-<sürüm>.exe
#>
param([switch]$OneFile, [switch]$NoInstaller)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$version = (Select-String -Path core.py -Pattern 'VERSION = "([^"]+)"').Matches[0].Groups[1].Value
Write-Host "WhoPass $version derleniyor..." -ForegroundColor Cyan

if (-not (Test-Path .venv-build)) { python -m venv .venv-build }
$py = ".\.venv-build\Scripts\python.exe"
& $py -m pip install --upgrade pip --quiet
& $py -m pip install -r requirements.txt pyinstaller --quiet

# Konsol uygulaması olarak derlenir (terminalden "WhoPass .env" çıktısı için gerekli).
# Çift tıklamayla açılınca konsol gizlenir ve uygulama penceresi (tkinter) görünür.
$pyArgs = @("--noconfirm", "--clean", "--name", "WhoPass", "--console",
            "--collect-data", "certifi", "--hidden-import", "gui", "--hidden-import", "kirici",
            "--add-data", "assets\whopass.ico;assets")
if ($OneFile) { $pyArgs += "--onefile" }
if (Test-Path assets\whopass.ico) { $pyArgs += @("--icon", "assets\whopass.ico") }
& $py -m PyInstaller @pyArgs whopass.py
if ($LASTEXITCODE -ne 0) { throw "PyInstaller basarisiz oldu." }

$exe = if ($OneFile) { "dist\WhoPass.exe" } else { "dist\WhoPass\WhoPass.exe" }
Write-Host "`nExe hazir: $exe" -ForegroundColor Green
Write-Host ("SHA-256: " + (Get-FileHash $exe -Algorithm SHA256).Hash)

if ($OneFile -or $NoInstaller) { exit 0 }

$candidates = @(
  "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
  "$env:ProgramFiles\Inno Setup 6\ISCC.exe",
  "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe"
)
$iscc = $candidates | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $iscc) {
  Write-Warning "Inno Setup bulunamadi, kurulum dosyasi olusturulmadi."
  Write-Host "Kurmak icin: winget install JRSoftware.InnoSetup  (sonra betigi yeniden calistir)"
  exit 0
}
& $iscc "/DAppVersion=$version" installer.iss
if ($LASTEXITCODE -ne 0) { throw "Inno Setup basarisiz oldu." }
$setup = "installer\WhoPass-Setup-$version.exe"
Write-Host "`nKurulum dosyasi hazir: $setup" -ForegroundColor Green
Write-Host ("SHA-256: " + (Get-FileHash $setup -Algorithm SHA256).Hash)
