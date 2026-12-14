param([string]$Python='python',[string]$OutDir=(Join-Path $PSScriptRoot 'dist'))
$ErrorActionPreference='Stop'
Push-Location -LiteralPath $PSScriptRoot
try {
    $work=Join-Path ([System.IO.Path]::GetTempPath()) ('mail-build-'+[guid]::NewGuid().ToString('N'))
    & $Python -m PyInstaller --noconfirm --clean --noconsole --onefile --noupx --name '메일_송수신기록_v2.0' --distpath "$OutDir" --specpath "$work" --workpath "$work" --add-data "$PSScriptRoot/sample.json:." --icon "$PSScriptRoot/mail.ico" --add-data "$PSScriptRoot/mail.ico:." --paths "$PSScriptRoot" "$PSScriptRoot/app.py"
    if($LASTEXITCODE -ne 0){throw 'Build failed'}
} finally { Pop-Location }
