<#
.SYNOPSIS
  Content Hub'ı uygulama gibi açar: hub çalışmıyorsa arka planda başlatır, ayrı bir pencerede gösterir.

.DESCRIPTION
  - Hub (Streamlit) yalnız bu bilgisayarda çalışır: http://localhost:8501. Model çağırmaz, paylaşım yapmaz.
  - Çalışıyorsa yeniden başlatmaz, yalnız pencereyi açar.
  - Pencere: Edge'in uygulama modu (adres çubuğu yok). Edge yoksa varsayılan tarayıcı.
  - Pencereyi kapatmak hub'ı durdurmaz; durdurmak için -Kapat.
  - Sunucu çıktısı data\hub-sunucu.log dosyasına yazılır (her başlatmada yenilenir).

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts\hub.ps1               # aç
  powershell -ExecutionPolicy Bypass -File scripts\hub.ps1 -KisayolKur   # masaüstüne "Content Hub" kısayolu
  powershell -ExecutionPolicy Bypass -File scripts\hub.ps1 -Kapat        # hub sunucusunu durdur
#>
param(
    [switch]$KisayolKur,
    [switch]$Kapat
)
$ErrorActionPreference = 'Stop'

$Kok = Split-Path -Parent $PSScriptRoot
$Port = 8501
$Adres = "http://localhost:$Port"
$Python = Join-Path $Kok '.venv\Scripts\python.exe'
$SunucuLog = Join-Path $Kok 'data\hub-sunucu.log'

function Get-HubSurecleri {
    @(Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue |
        Select-Object -ExpandProperty OwningProcess -Unique)
}

function Find-Edge {
    foreach ($yol in @("${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe",
                       "$env:ProgramFiles\Microsoft\Edge\Application\msedge.exe")) {
        if (Test-Path $yol) { return $yol }
    }
    return $null
}

if ($KisayolKur) {
    $masaustu = [Environment]::GetFolderPath('Desktop')
    $kisayol = Join-Path $masaustu 'Content Hub.lnk'
    $wsh = New-Object -ComObject WScript.Shell
    $k = $wsh.CreateShortcut($kisayol)
    $k.TargetPath = "$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe"
    $k.Arguments = "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$PSCommandPath`""
    $k.WorkingDirectory = $Kok
    $k.WindowStyle = 7   # simge durumunda başlar: konsol penceresi görünmez
    $k.Description = 'Content Hub: taslakları incele, onayla, arşivi takip et (yalnız bu bilgisayarda)'
    $edge = Find-Edge
    if ($edge) { $k.IconLocation = "$edge,0" }
    $k.Save()
    Write-Host "Kısayol hazır: $kisayol"
    exit 0
}

if ($Kapat) {
    $surecler = Get-HubSurecleri
    if (-not $surecler) { Write-Host 'Hub zaten çalışmıyor.'; exit 0 }
    $surecler | ForEach-Object { Stop-Process -Id $_ -Confirm:$false }
    Write-Host 'Hub durduruldu.'
    exit 0
}

if (-not (Get-HubSurecleri)) {
    if (-not (Test-Path $Python)) { throw "Python bulunamadı: $Python (önce .venv kurulmalı)" }
    Start-Process -FilePath $Python -ArgumentList '-m', 'streamlit', 'run', 'ui/hub.py' `
        -WorkingDirectory $Kok -WindowStyle Hidden `
        -RedirectStandardOutput $SunucuLog -RedirectStandardError "$SunucuLog.hata"
    $bitis = (Get-Date).AddSeconds(40)
    while (-not (Get-HubSurecleri)) {
        if ((Get-Date) -gt $bitis) { throw "Hub 40 saniyede açılmadı; ayrıntı: $SunucuLog.hata" }
        Start-Sleep -Milliseconds 500
    }
}

$edge = Find-Edge
if ($edge) { Start-Process -FilePath $edge -ArgumentList "--app=$Adres" }
else { Start-Process $Adres }
