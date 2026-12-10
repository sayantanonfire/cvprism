# Smoke-tests an unzipped bundle exactly as a user would run it (no system Python on PATH involved).
param([string]$Bundle = "dist\cvprism-windows")
$ErrorActionPreference = "Stop"
$root = Resolve-Path "$PSScriptRoot\.."
$b = Join-Path $root $Bundle
$env:CVPRISM_HOME = Join-Path $env:RUNNER_TEMP "bundle-home"
$py = Join-Path $b "python\python.exe"

& $py -m cvprism --version
if ($LASTEXITCODE -ne 0) { throw "version failed" }
& cmd /c "`"$b\cvprism.bat`" init --name bundle --role hub --vault `"$env:RUNNER_TEMP\bundle-vault`" --yes"
if ($LASTEXITCODE -ne 0) { throw "init failed" }
& cmd /c "`"$b\cvprism.bat`" log --raw `"Built a Windows bundle smoke test`" --skill powershell --depth 2"
if ($LASTEXITCODE -ne 0) { throw "log failed" }
$demo = Join-Path $env:RUNNER_TEMP "bundle-demo"
& cmd /c "`"$b\cvprism.bat`" demo --out `"$demo`" --format pdf,docx,md"
if ($LASTEXITCODE -ne 0) { throw "demo failed" }
$pdfs = Get-ChildItem -Recurse $demo -Filter cv.pdf
if ($pdfs.Count -lt 4) { throw "expected 4 PDFs, found $($pdfs.Count)" }
# doctor is informational here: CI has no Claude CLI, which doctor rightly reports as exit 1
& cmd /c "`"$b\cvprism.bat`" doctor"
# setup.bat copies the bundle to a chosen folder (no shortcuts in CI) and the copy runs
$inst = Join-Path $env:RUNNER_TEMP "Apps\cvprism"
& cmd /c "`"$b\setup.bat`" /folder `"$inst`" /noshortcuts /noopen"
if ($LASTEXITCODE -ne 0) { throw "setup.bat failed" }
& cmd /c "`"$inst\cvprism.bat`" --version"
if ($LASTEXITCODE -ne 0) { throw "installed copy failed" }
if (-not (Test-Path "$inst\Open cvprism.bat")) { throw "launcher missing" }
# the installed copy knows it is the Windows download, so in-app updates swap lib\cvprism
& "$inst\python\python.exe" -c "from cvprism import update; assert update.kind() == 'bundle', update.kind(); print('update kind:', update.kind())"
if ($LASTEXITCODE -ne 0) { throw "bundle not detected for updates" }
Write-Host "Bundle smoke test passed: $($pdfs.Count) PDFs built with the embedded Python."
exit 0
