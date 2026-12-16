#Requires -Version 5.1
$ErrorActionPreference = 'Stop'

$architecture = $env:PROCESSOR_ARCHITEW6432
if (!$architecture) {
    $architecture = $env:PROCESSOR_ARCHITECTURE
}
if ($architecture -ne 'AMD64') {
    throw 'This installer requires Windows x64.'
}

$tools = Join-Path $PSScriptRoot '.tools'
$uvVersion = '0.11.17'
$uvDirectory = Join-Path $tools "uv\$uvVersion"
$uv = Join-Path $uvDirectory 'uv.exe'

New-Item -ItemType Directory -Force -Path $uvDirectory | Out-Null
if (!(Test-Path -LiteralPath $uv -PathType Leaf)) {
    $archive = 'uv-x86_64-pc-windows-msvc.zip'
    $url = "https://github.com/astral-sh/uv/releases/download/$uvVersion/$archive"
    $sha256 = '35fc29e03e62f3cda769bc12773f3cb70ce305d0d36c0d8bd0c117dd0b3fcd14'
    $staging = Join-Path $tools ('.uv-' + [guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Path $staging | Out-Null
    try {
        Write-Host "Downloading uv $uvVersion..."
        $zip = Join-Path $staging $archive
        $ProgressPreference = 'SilentlyContinue'
        Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile $zip
        if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne $sha256) {
            throw "SHA-256 mismatch for $archive."
        }

        $expanded = Join-Path $staging 'expanded'
        Expand-Archive -LiteralPath $zip -DestinationPath $expanded
        $binary = Get-ChildItem -LiteralPath $expanded -Recurse -Filter uv.exe -File
        try {
            [IO.File]::Move($binary.FullName, $uv)
        } catch [IO.IOException] {
            if (!(Test-Path -LiteralPath $uv -PathType Leaf)) { throw }
        }
    } finally {
        Remove-Item -LiteralPath $staging -Recurse -Force
    }
}

$env:UV_CACHE_DIR = Join-Path $tools 'uv-cache'
$env:UV_PYTHON_INSTALL_DIR = Join-Path $tools 'python'
$env:UV_PYTHON_NO_REGISTRY = '1'
$env:UV_PROJECT_ENVIRONMENT = Join-Path $PSScriptRoot '.venv'

& $uv sync --project $PSScriptRoot --locked --managed-python
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

$python = Join-Path $env:UV_PROJECT_ENVIRONMENT 'Scripts\python.exe'
& $python -I (Join-Path $PSScriptRoot 'scripts\video.py') setup
exit $LASTEXITCODE
