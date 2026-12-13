param(
    [Parameter(Mandatory = $true)]
    [string]$Path
)

$certificateBase64 = $env:WINDOWS_CERTIFICATE_PFX_BASE64
$certificatePassword = $env:WINDOWS_CERTIFICATE_PASSWORD

if ([string]::IsNullOrWhiteSpace($certificateBase64) -or [string]::IsNullOrWhiteSpace($certificatePassword)) {
    Write-Host "Сертификат подписи не настроен; файл останется неподписанным."
    exit 0
}

if (-not (Test-Path -LiteralPath $Path)) {
    throw "Не найден файл для подписи: $Path"
}

$pfxPath = Join-Path $env:RUNNER_TEMP "pngtuber-codesign.pfx"
try {
    $pfxBytes = [Convert]::FromBase64String($certificateBase64)
    [System.IO.File]::WriteAllBytes($pfxPath, $pfxBytes)

    $kitsRoot = Join-Path ${env:ProgramFiles(x86)} "Windows Kits\10\bin"
    $signTool = Get-ChildItem -Path $kitsRoot -Filter "signtool.exe" -Recurse -ErrorAction SilentlyContinue |
        Where-Object { $_.FullName -match "\\x64\\signtool\.exe$" } |
        Sort-Object -Property FullName -Descending |
        Select-Object -First 1

    if ($null -eq $signTool) {
        throw "Не найден signtool.exe в Windows SDK."
    }

    & $signTool.FullName sign `
        /f $pfxPath `
        /p $certificatePassword `
        /fd SHA256 `
        /tr "http://timestamp.digicert.com" `
        /td SHA256 `
        /d "PNGТубер" `
        $Path
    if ($LASTEXITCODE -ne 0) {
        throw "Ошибка подписи файла: $Path"
    }

    & $signTool.FullName verify /pa /all $Path
    if ($LASTEXITCODE -ne 0) {
        throw "Проверка подписи не прошла: $Path"
    }
}
finally {
    if (Test-Path -LiteralPath $pfxPath) {
        Remove-Item -LiteralPath $pfxPath -Force
    }
}
