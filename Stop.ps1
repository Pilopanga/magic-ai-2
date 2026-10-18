$ErrorActionPreference='Stop'
$rootPath=$PSScriptRoot
$allProcesses=@(Get-CimInstance Win32_Process)
$owned=@($allProcesses | Where-Object { ($_.ExecutablePath -eq "$rootPath\.venv\Scripts\python.exe" -and $_.CommandLine -match 'uvicorn magic2.app:app|magic2.media') -or ($_.ExecutablePath -eq "$rootPath\tools\ollama\ollama.exe" -and $_.CommandLine -match 'serve|runner') })
$ids=[System.Collections.Generic.HashSet[int]]::new()
foreach($p in $owned){[void]$ids.Add($p.ProcessId)}
do{
 $added=$false
 foreach($p in $allProcesses){if($ids.Contains([int]$p.ParentProcessId) -and $ids.Add([int]$p.ProcessId)){$added=$true}}
}while($added)
foreach($p in @($allProcesses | Where-Object {$ids.Contains([int]$_.ProcessId)} | Sort-Object CreationDate -Descending)){Stop-Process -Id $p.ProcessId -ErrorAction SilentlyContinue}
