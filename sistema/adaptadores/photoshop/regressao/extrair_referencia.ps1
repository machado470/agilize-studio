# Extrai uma referência de regressão de um PSD (somente leitura): inventario.json + slide-NN.png + manifesto.json
# Uso: powershell -NoProfile -ExecutionPolicy Bypass -File extrair_referencia.ps1 -Psd "<arquivo.psd>" -Saida "<pasta NOVA>" [-LarguraSlide 1080] [-SemRender]
# Garantias: recusa pasta de saída existente; confere o SHA-256 do PSD antes e depois (falha se mudar); não deixa documentos abertos.
param([Parameter(Mandatory=$true)][string]$Psd, [Parameter(Mandatory=$true)][string]$Saida, [int]$LarguraSlide = 1080, [switch]$SemRender)
$ErrorActionPreference = "Stop"
$PsdAbs = (Resolve-Path -LiteralPath $Psd).Path
if (Test-Path -LiteralPath $Saida) { Write-Output "ERRO: a pasta de saída já existe; nada foi feito: $Saida"; exit 2 }
# conecta ANTES de criar qualquer pasta (uma falha de conexão não deixa resto); tenta por até 60 s se o Photoshop estiver ocupado
$ps = $null; for ($i = 0; $i -lt 12 -and -not $ps; $i++) { try { $ps = New-Object -ComObject Photoshop.Application; $null = $ps.Version } catch { $ps = $null; Start-Sleep -Seconds 5 } }
if (-not $ps) { Write-Output "ERRO: Photoshop não respondeu em 60 s; nada foi criado"; exit 3 }
$h0 = (Get-FileHash -Algorithm SHA256 -LiteralPath $PsdAbs).Hash.ToLower()
New-Item -ItemType Directory -Path $Saida | Out-Null; $SaidaAbs = (Resolve-Path -LiteralPath $Saida).Path
$jsx = Join-Path $PSScriptRoot "inventario_psd.jsx"
$docsAntes = $ps.Documents.Count
$t = [Diagnostics.Stopwatch]::StartNew()
try { $r = $ps.DoJavaScriptFile($jsx, @(($PsdAbs -replace '\\','/'), ($SaidaAbs -replace '\\','/'), "$LarguraSlide", $(if ($SemRender) { "sem-render" } else { "render" }))) }
catch { Write-Output ("ERRO no Photoshop: " + $_.Exception.Message); exit 4 }
$h1 = (Get-FileHash -Algorithm SHA256 -LiteralPath $PsdAbs).Hash.ToLower()
$docsDepois = $ps.Documents.Count
$arqs = @(Get-ChildItem -LiteralPath $SaidaAbs -File | Sort-Object Name | ForEach-Object { [ordered]@{ arquivo = $_.Name; bytes = $_.Length; sha256 = (Get-FileHash -Algorithm SHA256 -LiteralPath $_.FullName).Hash.ToLower() } })
$man = [ordered]@{ esquema = "agilize-studio/referencia@1"; origem_psd = $PsdAbs; psd_sha256_antes = $h0; psd_sha256_depois = $h1; psd_intacto = ($h0 -eq $h1)
  photoshop = $ps.Version; largura_slide = $LarguraSlide; resultado_jsx = "$r"; segundos = [int]$t.Elapsed.TotalSeconds; criado_em = (Get-Date -Format s)
  documentos_abertos_antes = $docsAntes; documentos_abertos_depois = $docsDepois; arquivos = $arqs }
($man | ConvertTo-Json -Depth 5) | Out-File -LiteralPath (Join-Path $SaidaAbs "manifesto.json") -Encoding utf8
Write-Output ("{0} · PSD intacto: {1} · {2} s · docs abertos {3}→{4} · {5} arquivo(s)" -f $r, ($h0 -eq $h1), [int]$t.Elapsed.TotalSeconds, $docsAntes, $docsDepois, $arqs.Count)
if ($h0 -ne $h1) { Write-Output "FALHA: o PSD mudou durante a leitura"; exit 5 }
if ($docsDepois -ne $docsAntes) { Write-Output "AVISO: quantidade de documentos abertos mudou" }
exit 0
