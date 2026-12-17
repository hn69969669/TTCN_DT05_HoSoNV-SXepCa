param(
    [Parameter(Mandatory)][string]$Server,
    [Parameter(Mandatory)][string]$Database,
    [ValidateRange(1024,65535)][int]$Port=8082,
    [string]$Python
)
$ErrorActionPreference='Stop'
$root=(Resolve-Path (Join-Path $PSScriptRoot '..')).Path
if (-not $Python) {
    $Python=Join-Path $root '.venv\Scripts\python.exe'
}
$Python=(Resolve-Path -LiteralPath $Python).Path
$demoEnv = @{
    DJANGO_SETTINGS_MODULE='config.settings_demo'; DJANGO_DEBUG='false'
    DT05_SQL_HOST=$Server; DT05_SQL_DATABASE=$Database
    DT05_SQL_USER=$null; DT05_SQL_PASSWORD=$null; DT05_ENV_FILE=$null; DT05_TEST_DATABASE=$null
}
$previous=@{}
foreach($key in $demoEnv.Keys) { $previous[$key]=[Environment]::GetEnvironmentVariable($key,'Process') }
Push-Location -LiteralPath $root
try {
    foreach($key in $demoEnv.Keys) { [Environment]::SetEnvironmentVariable($key,$demoEnv[$key],'Process') }
    & $Python -X utf8 manage.py serve_demo --port $Port --settings=config.settings_demo
    $result=$LASTEXITCODE
} finally {
    foreach($key in $previous.Keys) { [Environment]::SetEnvironmentVariable($key,$previous[$key],'Process') }
    Pop-Location
}
exit $result
