param([switch]$NoBrowser)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
foreach($folder in @('reports','data','uploads','models','tools')){
 New-Item -ItemType Directory -Path (Join-Path $PSScriptRoot $folder) -Force | Out-Null
}
if(-not (Test-Path -LiteralPath "$PSScriptRoot\.venv\Scripts\python.exe")){
 throw 'Falta el entorno Python. Ejecutar Setup.ps1.'
}
if(-not (Test-Path -LiteralPath "$PSScriptRoot\tools\ollama\ollama.exe")){
 throw 'Falta Ollama portable. Ejecutar Setup.ps1 -DownloadOllama.'
}
$env:OLLAMA_HOST = '127.0.0.1:11435'
$env:OLLAMA_MODELS = Join-Path $PSScriptRoot 'models\ollama'
$env:OLLAMA_NO_CLOUD = '1'
$env:OLLAMA_MAX_LOADED_MODELS = '1'
try { Invoke-RestMethod 'http://127.0.0.1:11435/api/version' -TimeoutSec 2 | Out-Null }
catch { Start-Process -FilePath "$PSScriptRoot\tools\ollama\ollama.exe" -ArgumentList 'serve' -WindowStyle Hidden -RedirectStandardOutput "$PSScriptRoot\reports\ollama-out.log" -RedirectStandardError "$PSScriptRoot\reports\ollama-error.log" }
try { Invoke-RestMethod 'http://127.0.0.1:8770/api/models' -TimeoutSec 2 | Out-Null }
catch { Start-Process -FilePath "$PSScriptRoot\.venv\Scripts\python.exe" -ArgumentList '-m uvicorn magic2.app:app --host 127.0.0.1 --port 8770' -WorkingDirectory $PSScriptRoot -WindowStyle Hidden -RedirectStandardOutput "$PSScriptRoot\reports\server-out.log" -RedirectStandardError "$PSScriptRoot\reports\server-error.log" }
$ready=$false
for($attempt=0;$attempt -lt 40;$attempt++){
 try { Invoke-RestMethod 'http://127.0.0.1:8770/api/models' -TimeoutSec 2 | Out-Null; $ready=$true; break }
 catch { Start-Sleep -Milliseconds 250 }
}
if(-not $ready){throw 'La aplicación no inició. Revisar reports/server-error.log.'}
if(-not $NoBrowser){Start-Process 'http://127.0.0.1:8770'}
