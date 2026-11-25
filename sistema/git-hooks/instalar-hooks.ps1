# Reinstala as proteções Git do AGILIZE STUDIO neste repositório (idempotente).
# Uso (na raiz AGILIZE):  powershell -NoProfile -ExecutionPolicy Bypass -File sistema\git-hooks\instalar-hooks.ps1
$ErrorActionPreference = "Stop"
$raiz = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
git -C $raiz config core.hooksPath sistema/git-hooks
foreach ($r in @(git -C $raiz remote)) { Write-Output "AVISO: remoto '$r' encontrado. Este repositório é exclusivamente local; o hook pre-push bloqueia qualquer envio." }
Write-Output ("hooksPath = " + (git -C $raiz config core.hooksPath))
foreach ($h in "pre-commit","pre-push") { if (-not (Test-Path (Join-Path $PSScriptRoot $h))) { throw "hook ausente: $h" } }
Write-Output "proteções ativas: pre-commit (anti-chave) e pre-push (anti-publicação)"