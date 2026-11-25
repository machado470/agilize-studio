# Executa os vetores do núcleo ES3 dentro do Photoshop (ExtendScript real) e grava o resultado numa pasta NOVA.
# Uso: powershell -NoProfile -ExecutionPolicy Bypass -File testes\nucleo\executar_es3_photoshop.ps1 [-Repeticoes 2]
# Garantias: não abre, cria nem salva documentos (o host só lê arquivos); recusa pasta existente; registra docs abertos antes/depois.
param([int]$Repeticoes = 2)
$ErrorActionPreference = "Stop"
$Raiz = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot "..\..")).Path
$Saida = Join-Path $Raiz ("testes\nucleo\resultados\photoshop_" + (Get-Date -Format "yyyyMMdd-HHmmss"))
if (Test-Path -LiteralPath $Saida) { Write-Output "ERRO: a pasta de saída já existe; nada foi feito: $Saida"; exit 2 }
$ps = $null; for ($i = 0; $i -lt 12 -and -not $ps; $i++) { try { $ps = New-Object -ComObject Photoshop.Application; $null = $ps.Version } catch { $ps = $null; Start-Sleep -Seconds 5 } }
if (-not $ps) { Write-Output "ERRO: Photoshop não respondeu em 60 s; nada foi criado"; exit 3 }
$docsAntes = $ps.Documents.Count
$jsx = Join-Path $Raiz "testes\nucleo\es3\host_photoshop.jsx"
$t = [Diagnostics.Stopwatch]::StartNew()
try { $r = $ps.DoJavaScriptFile($jsx, @(($Raiz -replace '\\','/'), "$Repeticoes")) }
catch { Write-Output ("ERRO no Photoshop: " + $_.Exception.Message); exit 4 }
$docsDepois = $ps.Documents.Count
New-Item -ItemType Directory -Path $Saida | Out-Null
[IO.File]::WriteAllText((Join-Path $Saida "resultado.json"), "$r", (New-Object Text.UTF8Encoding($false)))
# entradas usadas (SHA-256): o teste Python só aceita esta evidência se os arquivos atuais forem os mesmos
$ent = [ordered]@{}
$lista = @(Get-ChildItem (Join-Path $Raiz "sistema\nucleo\jsx") -File) + @(Get-ChildItem (Join-Path $Raiz "testes\nucleo\es3") -File) +
         @(Get-ChildItem (Join-Path $Raiz "testes\nucleo\vetores") -File) + @(Get-ChildItem (Join-Path $Raiz "testes\nucleo\fixtures") -File) +
         @(Get-Item (Join-Path $Raiz "marcas\agilize\identidade\gerados\tokens.json")) +
         @(Get-Item (Join-Path $Raiz "testes\identidade\fixtures\marca-ficticia\identidade\gerados\tokens.json"))
foreach ($a in ($lista | Sort-Object FullName)) { $ent[$a.FullName.Substring($Raiz.Length + 1).Replace('\','/')] = (Get-FileHash -Algorithm SHA256 -LiteralPath $a.FullName).Hash.ToLower() }
[IO.File]::WriteAllText((Join-Path $Saida "entradas.json"), ($ent | ConvertTo-Json), (New-Object Text.UTF8Encoding($false)))
Write-Output ("Photoshop {0} · {1} s · docs abertos {2}→{3} · {4} bytes · {5}" -f $ps.Version, [int]$t.Elapsed.TotalSeconds, $docsAntes, $docsDepois, ("$r").Length, $Saida)
if ($docsDepois -ne $docsAntes) { Write-Output "AVISO: quantidade de documentos abertos mudou"; exit 6 }
exit 0
