param(
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$LangflowArgs
)

$ErrorActionPreference = 'Stop'

$projectRoot = Split-Path -Parent $PSScriptRoot
$python = Join-Path $projectRoot '.venv-langflow\Scripts\python.exe'
$langflow = Join-Path $projectRoot '.venv-langflow\Scripts\langflow.exe'
$componentsPath = Join-Path $projectRoot 'langflow_components'
$envFile = Join-Path $projectRoot '.env'

if (-not (Test-Path -LiteralPath $python -PathType Leaf) -or
    -not (Test-Path -LiteralPath $langflow -PathType Leaf)) {
    throw "Langflow n'est pas installe dans .venv-langflow. Suivez d'abord les etapes du README."
}

if (-not (Test-Path -LiteralPath $componentsPath -PathType Container)) {
    throw "Dossier des composants Langflow introuvable : $componentsPath"
}

$passwordInEnvFile = $false
if (Test-Path -LiteralPath $envFile -PathType Leaf) {
    $passwordInEnvFile = [bool](Select-String -Path $envFile -Pattern '^\s*LANGFLOW_SUPERUSER_PASSWORD\s*=\s*\S+' -Quiet)
}
if ([string]::IsNullOrWhiteSpace($env:LANGFLOW_SUPERUSER_PASSWORD) -and -not $passwordInEnvFile) {
    throw "Definissez LANGFLOW_SUPERUSER_PASSWORD dans .env ou dans l'environnement."
}

$env:PYTHONPATH = $projectRoot
$env:LANGFLOW_COMPONENTS_PATH = $componentsPath

Push-Location $projectRoot
try {
    $commandArguments = @('run')
    if (Test-Path -LiteralPath $envFile -PathType Leaf) {
        $commandArguments += @('--env-file', $envFile)
    }
    if ($LangflowArgs) {
        $commandArguments += $LangflowArgs
    }

    & $langflow @commandArguments
    if ($LASTEXITCODE -ne 0) {
        throw "Langflow s'est arrete avec le code $LASTEXITCODE."
    }
}
finally {
    Pop-Location
}
