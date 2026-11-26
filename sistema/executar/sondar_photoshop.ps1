# Sonda do Photoshop (P1.3.6), somente leitura: NAO abre o programa (GetActiveObject), NAO cria nem altera documentos.
# Imprime UMA linha JSON: disponivel, versao, documentos_abertos, documentos_nao_salvos (so contagens: nenhum nome de
# documento do usuario sai daqui). Se o Photoshop estiver ocupado (dialogo aberto, script rodando), a chamada COM
# bloqueia: quem chama (executor) aplica o limite de tempo e trata como 'sem_resposta'.
param([string]$ProgId = "Photoshop.Application")
$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = New-Object Text.UTF8Encoding($false)
function Saida($o) { Write-Output (ConvertTo-Json $o -Compress) }
try { $ps = [Runtime.InteropServices.Marshal]::GetActiveObject($ProgId) }
catch {
    $ex = $_.Exception
    if ($ex.InnerException) { $ex = $ex.InnerException }        # o PowerShell embrulha a COMException
    $h = "{0:X8}" -f $ex.HResult
    $motivo = "com"
    if ($h -eq "800401E3") { $motivo = "nao_aberto" }            # MK_E_UNAVAILABLE: registrado, mas nao esta rodando
    elseif ($h -eq "800401F3") { $motivo = "nao_registrado" }    # CO_E_CLASSSTRING: ProgID desconhecido
    Saida @{ disponivel = $false; motivo = $motivo; hresult = $h }
    exit 0
}
try {
    $v = [string]$ps.Version
    $n = [int]$ps.Documents.Count
    $ns = 0
    for ($i = 1; $i -le $n; $i++) { try { if (-not $ps.Documents.Item($i).Saved) { $ns++ } } catch { $ns++ } }
    Saida @{ disponivel = $true; versao = $v; documentos_abertos = $n; documentos_nao_salvos = $ns }
} catch {
    Saida @{ disponivel = $false; motivo = "com"; hresult = ("{0:X8}" -f $_.Exception.HResult) }
}
