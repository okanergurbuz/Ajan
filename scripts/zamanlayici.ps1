<#
.SYNOPSIS
  Content Hub zamanlayıcısı: Windows Görev Zamanlayıcı'ya pipeline görevini kurar, kaldırır ya da durumunu gösterir.

.DESCRIPTION
  Görev pazartesi, çarşamba ve cuma 08:00'de `python -m app.zamanla` çalıştırır (pipeline → yedek).
  - Bilgisayar o saatte kapalıysa açılınca çalışır (StartWhenAvailable).
  - İnternet yoksa başlamaz; pilde de çalışır; 30 dakikadan uzun sürerse durdurulur; aynı anda ikinci kopya açılmaz.
  - Yalnız bu kullanıcı oturum açmışken çalışır: Windows şifresi hiçbir yere kaydedilmez.
  - Konsol penceresi açılmaz (pythonw); çıktı data\zamanlayici.log dosyasında.
  - Aynı gün iki kez para harcanmaz: app.zamanla son pipeline koşusundan 20 saat geçmediyse "atlandı" der.
  Hiçbir şey paylaşılmaz; görev yalnız taslak üretir.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts\zamanlayici.ps1 -Kur
  powershell -ExecutionPolicy Bypass -File scripts\zamanlayici.ps1 -Durum
  powershell -ExecutionPolicy Bypass -File scripts\zamanlayici.ps1 -Kaldir
#>
param(
    [switch]$Kur,
    [switch]$Kaldir,
    [switch]$Durum
)
$ErrorActionPreference = 'Stop'

$GorevAdi = 'ContentHub-pipeline'
$Gunler = @('Monday', 'Wednesday', 'Friday')
$Saat = '08:00'
$Kok = Split-Path -Parent $PSScriptRoot
$Python = Join-Path $Kok '.venv\Scripts\pythonw.exe'
$Log = Join-Path $Kok 'data\zamanlayici.log'

if (@($Kur, $Kaldir, $Durum | Where-Object { $_ }).Count -ne 1) {
    Write-Host 'Tam olarak birini seç: -Kur, -Kaldir ya da -Durum'
    exit 2
}

if ($Kur) {
    if (-not (Test-Path $Python)) { throw "pythonw bulunamadı: $Python (önce .venv kurulmalı)" }
    $eylem = New-ScheduledTaskAction -Execute $Python -Argument '-m app.zamanla' -WorkingDirectory $Kok
    # Başlangıç yarından: bugünün geçmiş 08:00'i "kaçırılmış koşu" sayılıp hemen çalışmasın.
    $baslangic = (Get-Date).Date.AddDays(1).Add([TimeSpan]::Parse($Saat))
    $tetik = New-ScheduledTaskTrigger -Weekly -DaysOfWeek $Gunler -At $baslangic
    $ayar = New-ScheduledTaskSettingsSet -StartWhenAvailable -RunOnlyIfNetworkAvailable `
        -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
        -ExecutionTimeLimit (New-TimeSpan -Minutes 30) -MultipleInstances IgnoreNew
    $kim = New-ScheduledTaskPrincipal -UserId "$env:USERDOMAIN\$env:USERNAME" -LogonType Interactive -RunLevel Limited
    Register-ScheduledTask -TaskName $GorevAdi -Action $eylem -Trigger $tetik -Settings $ayar -Principal $kim `
        -Description 'Content Hub: haber topla, taslak yaz, yedek al. Paylaşım yok; taslaklar hub''da.' -Force | Out-Null
    $bilgi = Get-ScheduledTaskInfo -TaskName $GorevAdi
    Write-Host "Kuruldu: $GorevAdi · $($Gunler -join ', ') $Saat · sıradaki: $($bilgi.NextRunTime)"
}
elseif ($Kaldir) {
    if (Get-ScheduledTask -TaskName $GorevAdi -ErrorAction SilentlyContinue) {
        Unregister-ScheduledTask -TaskName $GorevAdi -Confirm:$false
        Write-Host "Kaldırıldı: $GorevAdi (log ve veritabanı yerinde duruyor)"
    }
    else { Write-Host "Görev zaten yok: $GorevAdi" }
}
else {
    $gorev = Get-ScheduledTask -TaskName $GorevAdi -ErrorAction SilentlyContinue
    if (-not $gorev) { Write-Host "Görev kurulu değil. Kurmak için: scripts\zamanlayici.ps1 -Kur"; exit 0 }
    $bilgi = Get-ScheduledTaskInfo -TaskName $GorevAdi
    Write-Host "Görev: $GorevAdi · durum: $($gorev.State)"
    Write-Host "Son çalışma: $($bilgi.LastRunTime) · sonuç kodu: $($bilgi.LastTaskResult) (0 = tamam, 3 = tavan)"
    Write-Host "Sıradaki: $($bilgi.NextRunTime)"
    if (Test-Path $Log) {
        Write-Host ''
        Write-Host 'Log dosyasının son özeti:'
        Get-Content -Path $Log -Encoding UTF8 | Where-Object { $_ -like 'Özet:*' } | Select-Object -Last 3
    }
}
