param([string]$PythonExecutable='', [switch]$DownloadOllama, [switch]$DownloadModels)
$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
if (-not (Test-Path -LiteralPath '.venv\Scripts\python.exe')) {
 if ($PythonExecutable) { & $PythonExecutable -m venv .venv }
 else { & py -3.12 -m venv .venv }
 if ($LASTEXITCODE -ne 0) { throw 'No se pudo crear el entorno. Instalar Python 3.12 o indicar -PythonExecutable.' }
}
& .\.venv\Scripts\python.exe -m pip install -r requirements.lock.txt
if ($LASTEXITCODE -ne 0) { throw 'No se pudieron instalar las dependencias.' }
& .\.venv\Scripts\python.exe scripts\prepare_local.py
if ($LASTEXITCODE -ne 0) { throw 'No se pudieron preparar los directorios locales.' }
if ($DownloadOllama -and -not (Test-Path -LiteralPath 'tools\ollama\ollama.exe')) {
 $archive=Join-Path $PSScriptRoot 'tools\ollama-v0.40.6.zip'
 Invoke-WebRequest 'https://github.com/ollama/ollama/releases/download/v0.40.6/ollama-windows-amd64.zip' -OutFile $archive
 Expand-Archive -LiteralPath $archive -DestinationPath 'tools\ollama' -Force
}
if ($DownloadModels) {
 if (-not (Test-Path -LiteralPath 'tools\ollama\ollama.exe')) { throw 'Usar también -DownloadOllama, o instalar el runtime portable en tools/ollama.' }
 $env:OLLAMA_HOST='127.0.0.1:11435'
 $env:OLLAMA_MODELS=Join-Path $PSScriptRoot 'models\ollama'
 $env:OLLAMA_NO_CLOUD='1'
 & .\Start.ps1 -NoBrowser
 foreach ($model in @('qwen3:8b','qwen3.5:4b')) {
  & .\tools\ollama\ollama.exe pull $model
  if ($LASTEXITCODE -ne 0) { throw "No se pudo descargar $model" }
 }
 & .\.venv\Scripts\python.exe scripts\prepare_local.py --whisper
 if ($LASTEXITCODE -ne 0) { throw 'No se pudo descargar Whisper.' }
}
Write-Host 'Preparación terminada. Para abrir la interfaz: Iniciar.cmd'
