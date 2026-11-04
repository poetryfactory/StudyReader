# 默认使用 PowerShell 7。无需修改全局 Codex 配置。
$ErrorActionPreference = 'Stop'
$bundledPython = Join-Path $env:USERPROFILE '.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
$readerPython = if (Test-Path -LiteralPath $bundledPython) { $bundledPython } else { (Get-Command python).Source }
& $readerPython -c 'import pypdf'
if ($LASTEXITCODE -ne 0) {
    throw '缺少 pypdf，请按 README 在独立环境中安装 requirements.txt。'
}
Set-Location -LiteralPath $PSScriptRoot
& $readerPython app.py
