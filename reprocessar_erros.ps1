# =============================================================
#  Reprocessar somente os registros com ERRO
#  Filtra o CSV de resultados e cria um novo CSV de entrada
# =============================================================

$resultadosCsv = ".\resultados_migracao.csv"
$novoCsvEntrada = ".\laudos_reprocessar.csv"

if (-not (Test-Path $resultadosCsv)) {
    Write-Host "Arquivo $resultadosCsv nao encontrado." -ForegroundColor Red
    Read-Host "Pressione Enter para sair"
    exit 1
}

$dados  = Import-Csv -Path $resultadosCsv
$erros  = $dados | Where-Object { $_.status -eq "ERRO" }
$total  = $erros.Count

if ($total -eq 0) {
    Write-Host "Nenhum registro com ERRO encontrado. Nada a reprocessar!" -ForegroundColor Green
    Read-Host "Pressione Enter para sair"
    exit 0
}

# Gera novo CSV de entrada com os ACs que falharam
"cd_item_pedido_his" | Out-File $novoCsvEntrada -Encoding UTF8
$erros | ForEach-Object { $_.accession_number } | Out-File $novoCsvEntrada -Append -Encoding UTF8

Write-Host ""
Write-Host "  $total registros com ERRO exportados para: $novoCsvEntrada" -ForegroundColor Yellow
Write-Host "  Edite o CsvInput em migracao.ps1 para apontar para esse arquivo" -ForegroundColor Gray
Write-Host "  e execute novamente." -ForegroundColor Gray
Write-Host ""
Read-Host "Pressione Enter para sair"
