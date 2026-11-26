# Chama o adaptador Photoshop (executar_trabalho.jsx) por COM. Usado por python\adaptador_photoshop\executar.py.
# Não valida nada sozinho: o Python valida antes e o ES3 revalida. Imprime UMA linha JSON (o resultado do ES3).
# P1.3.6: -Controle (opcional) = pasta do executor em <raiz>\.execucoes\<id> (pulso e cancelamento; o ES3 confere o lugar).
param([Parameter(Mandatory = $true)][string]$Trabalho, [Parameter(Mandatory = $true)][string]$Hash, [string]$Controle = "")
$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = New-Object Text.UTF8Encoding($false)
$jsx = Join-Path $PSScriptRoot "executar_trabalho.jsx"
$ps = $null
for ($i = 0; $i -lt 12 -and -not $ps; $i++) { try { $ps = New-Object -ComObject Photoshop.Application; $null = $ps.Version } catch { $ps = $null; Start-Sleep -Seconds 5 } }
if (-not $ps) { Write-Output '{"ok":false,"etapa":"com","erro":{"codigo":"ERRO_EXTERNO","mensagem":"Photoshop nao respondeu em 60 s","contexto":{}}}'; exit 3 }
$argumentos = @(($Trabalho -replace '\\', '/'), $Hash)
if ($Controle -ne "") { $argumentos += ($Controle -replace '\\', '/') }
try { $r = $ps.DoJavaScriptFile($jsx, $argumentos) }
catch { $m = ($_.Exception.Message -replace '["\\\r\n]', ' '); Write-Output ('{"ok":false,"etapa":"com","erro":{"codigo":"ERRO_EXTERNO","mensagem":"' + $m + '","contexto":{}}}'); exit 4 }
Write-Output ("$r" -replace "[\r\n]", "")
