# =============================================================
#  Migracao de Laudos - RIS -> PACS
#  Versao PowerShell - leve, sem interface, configuravel
# =============================================================

# -------------------------------------------------------------
#  CONFIGURACOES - edite aqui antes de rodar
# -------------------------------------------------------------
$config = @{
    RisBaseUrl    = "http://SEU-SERVIDOR-RIS:PORTA"
    TokenKey      = "SEU-GUID-DE-TOKEN-AQUI"
    PdfPath       = "/api/v1/Laudo/ris/acnumber"
    PacsUrl       = "https://SEU-SERVIDOR-PACS/external/study-report-pdf"
    AccessKey     = "SUA-ACCESS-KEY-AQUI"
    CsvInput      = ".\laudos.csv"
    CsvDelimiter  = ","
    CsvOutput     = ".\resultados_migracao.csv"
    DelayMs       = 0
    StopOnError   = $false
    SkipEmptyPdf  = $true
    TimeoutSec    = 30
    RetryCount    = 2
    RetryDelayMs  = 1500
}
# -------------------------------------------------------------
#  FIM DAS CONFIGURACOES
# -------------------------------------------------------------

$ErrorActionPreference = "Continue"

function Write-Step { param($m) Write-Host "" ; Write-Host "[>>] $m" -ForegroundColor Cyan }
function Write-OK   { param($m) Write-Host "  [OK] $m" -ForegroundColor Green }
function Write-Warn { param($m) Write-Host "  [!!] $m" -ForegroundColor Yellow }
function Write-Fail { param($m) Write-Host "  [XX] $m" -ForegroundColor Red }
function Write-Info { param($m) Write-Host "       $m" -ForegroundColor Gray }

function Get-Ts { return (Get-Date).ToString("yyyy-MM-dd HH:mm:ss") }

function Write-ResultCsv {
    param($CsvPath, $Ac, $Status, $Message)
    $msg = $Message -replace '"', "'"
    $row = '"' + (Get-Ts) + '","' + $Ac + '","' + $Status + '","' + $msg + '"'
    Add-Content -Path $CsvPath -Value $row -Encoding UTF8
}

function Get-RisToken {
    param($BaseUrl, $TokenKey, $TimeoutSec)
    $url = $BaseUrl + "/api/v1/Integracao/GetToken/" + $TokenKey
    $resp = Invoke-RestMethod -Uri $url -Method Get -TimeoutSec $TimeoutSec
    $token = $null
    foreach ($field in @("token","Token","access_token","accessToken","data")) {
        if ($resp.PSObject.Properties[$field]) {
            $val = $resp.$field
            if ($val -and $val.Length -gt 10) { $token = $val; break }
        }
    }
    if (-not $token) {
        foreach ($prop in $resp.PSObject.Properties) {
            if ($prop.Value -is [string] -and $prop.Value.Length -gt 10) {
                $token = $prop.Value; break
            }
        }
    }
    if (-not $token) { throw "Token nao encontrado na resposta da API" }
    return $token
}

function Get-PdfBase64 {
    param($BaseUrl, $PdfPath, $Token, $AcNumber, $TimeoutSec)
    $url     = $BaseUrl.TrimEnd("/") + "/" + $PdfPath.TrimStart("/")
    $headers = @{ Authorization = "Bearer " + $Token }
    $body    = '{"acnumber":"' + $AcNumber + '"}'
    $resp = Invoke-RestMethod -Uri $url -Method Post -Headers $headers `
             -Body $body -ContentType "application/json" -TimeoutSec $TimeoutSec
    $b64 = $null
    foreach ($field in @("pdf","Pdf","base64","Base64","result","Result","data","Data","content","Content","laudo","reportBase64")) {
        if ($resp.PSObject.Properties[$field]) {
            $val = $resp.$field
            if ($val -and $val.Length -gt 20) { $b64 = $val; break }
        }
    }
    if (-not $b64 -and $resp -is [string] -and $resp.Length -gt 20) {
        $b64 = $resp
    }
    return $b64
}

function Send-ToPacs {
    param($PacsUrl, $AccessKey, $AcNumber, $ReportBase64, $TimeoutSec)
    $bodyObj = @{
        accessKey       = $AccessKey
        accessionNumber = [string]$AcNumber
        reportBase64    = $ReportBase64
    }
    $body = $bodyObj | ConvertTo-Json -Compress
    $resp = Invoke-RestMethod -Uri $PacsUrl -Method Post `
             -ContentType "application/json" -Body $body -TimeoutSec $TimeoutSec
    return ($resp | ConvertTo-Json -Compress)
}

# ================================================================
#  INICIO
# ================================================================
Clear-Host
Write-Host ""
Write-Host "  =============================================" -ForegroundColor Blue
Write-Host "   Migracao de Laudos  -  RIS -> PACS"          -ForegroundColor White
Write-Host "  =============================================" -ForegroundColor Blue
Write-Host "  Entrada  : " -NoNewline -ForegroundColor Gray ; Write-Host $config.CsvInput
Write-Host "  Saida    : " -NoNewline -ForegroundColor Gray ; Write-Host $config.CsvOutput
Write-Host "  RIS      : " -NoNewline -ForegroundColor Gray ; Write-Host $config.RisBaseUrl
Write-Host "  PACS     : " -NoNewline -ForegroundColor Gray ; Write-Host $config.PacsUrl
Write-Host ""

Write-Step "Verificando arquivo de entrada"
if (-not (Test-Path $config.CsvInput)) {
    Write-Fail ("Arquivo nao encontrado: " + $config.CsvInput)
    Write-Info "Edite o campo CsvInput nas CONFIGURACOES do script."
    Read-Host "Pressione Enter para sair"
    exit 1
}

$csvData = Import-Csv -Path $config.CsvInput -Delimiter $config.CsvDelimiter
if (-not $csvData) {
    Write-Fail "CSV vazio ou sem dados"
    exit 1
}

$colName = "cd_item_pedido_his"
$colNames = $csvData[0].PSObject.Properties.Name
if ($colNames -notcontains $colName) {
    Write-Fail ("Coluna '" + $colName + "' nao encontrada.")
    Write-Info ("Colunas disponiveis: " + ($colNames -join ", "))
    Read-Host "Pressione Enter para sair"
    exit 1
}

$acList = @($csvData | ForEach-Object { $_.$colName.Trim() } | Where-Object { $_ -ne "" })
$total  = $acList.Count
Write-OK ("$total registros carregados")

$avgSec  = 2.5 + ($config.DelayMs / 1000)
$estSec  = [int]($total * $avgSec)
$estH    = [math]::Floor($estSec / 3600)
$estM    = [math]::Floor(($estSec % 3600) / 60)
Write-Info ("Estimativa: ~" + $estH + "h " + $estM + "min para " + $total + " registros")

$jaProcessados = @{}
if (Test-Path $config.CsvOutput) {
    Write-Warn "Arquivo de saida existente encontrado - carregando OK anteriores para pular reprocessamento..."
    $prev = Import-Csv -Path $config.CsvOutput
    foreach ($row in $prev) {
        if ($row.status -eq "OK") {
            $jaProcessados[$row.accession_number] = $true
        }
    }
    Write-OK ($jaProcessados.Count.ToString() + " registros OK anteriores serao pulados")
} else {
    "timestamp,accession_number,status,mensagem" | Out-File -FilePath $config.CsvOutput -Encoding UTF8
}

Write-Host ""
$conf = Read-Host ("Iniciar processamento de " + $total + " registros? (S/N)")
if ($conf -notmatch "^[Ss]") {
    Write-Warn "Cancelado."
    exit 0
}

$ok      = 0
$erros   = 0
$pulados = 0
$inicio  = Get-Date

Write-Host ""
Write-Host ("  Iniciado: " + (Get-Ts)) -ForegroundColor White
Write-Host "  Pressione CTRL+C para cancelar" -ForegroundColor Gray
Write-Host ""

for ($i = 0; $i -lt $total; $i++) {
    $ac      = $acList[$i]
    $pct     = [math]::Round((($i + 1) / $total) * 100)
    $itemNum = $i + 1

    $elapsed   = (Get-Date) - $inicio
    $itemsDone = $ok + $erros + $pulados
    if ($itemsDone -gt 0) {
        $avgItem = $elapsed.TotalSeconds / $itemsDone
        $restSec = [int](($total - $i) * $avgItem)
        $restH   = [math]::Floor($restSec / 3600)
        $restM   = [math]::Floor(($restSec % 3600) / 60)
        $eta     = $restH.ToString() + "h" + $restM.ToString() + "min"
    } else {
        $eta = "calculando"
    }

    $filled  = [math]::Floor($pct / 5)
    $bar     = ("" + "#" * $filled + "-" * (20 - $filled))
    $line    = "`r  [" + $bar + "] " + $pct + "% | " + $itemNum + "/" + $total + " | OK:" + $ok + " ERR:" + $erros + " | ETA: " + $eta + "   "
    Write-Host $line -NoNewline -ForegroundColor White

    if ($jaProcessados.ContainsKey($ac)) {
        $pulados++
        continue
    }

    $sucesso   = $false
    $tentativa = 0

    while (-not $sucesso -and $tentativa -le $config.RetryCount) {
        if ($tentativa -gt 0) {
            Write-Host ""
            Write-Warn ("  Tentativa " + $tentativa + " para AC: " + $ac)
            Start-Sleep -Milliseconds $config.RetryDelayMs
        }
        $tentativa++

        try {
            $tok = Get-RisToken -BaseUrl $config.RisBaseUrl -TokenKey $config.TokenKey -TimeoutSec $config.TimeoutSec

            $b64 = Get-PdfBase64 -BaseUrl $config.RisBaseUrl -PdfPath $config.PdfPath `
                                 -Token $tok -AcNumber $ac -TimeoutSec $config.TimeoutSec

            if (-not $b64) {
                if ($config.SkipEmptyPdf) {
                    Write-Host ""
                    Write-Warn ("  PDF vazio para AC " + $ac + " - pulando")
                    Write-ResultCsv -CsvPath $config.CsvOutput -Ac $ac -Status "PULADO" -Message "PDF vazio"
                    $pulados++
                } else {
                    throw "PDF retornou vazio"
                }
                $sucesso = $true
            } else {
                $pacsResp = Send-ToPacs -PacsUrl $config.PacsUrl -AccessKey $config.AccessKey `
                                        -AcNumber $ac -ReportBase64 $b64 -TimeoutSec $config.TimeoutSec
                Write-ResultCsv -CsvPath $config.CsvOutput -Ac $ac -Status "OK" -Message $pacsResp
                $ok++
                $sucesso = $true
            }

        } catch {
            $errMsg = $_.ToString()
            if ($tentativa -gt $config.RetryCount) {
                Write-Host ""
                Write-Fail ("  ERRO AC " + $ac + " : " + $errMsg)
                Write-ResultCsv -CsvPath $config.CsvOutput -Ac $ac -Status "ERRO" -Message $errMsg
                $erros++
                $sucesso = $true
                if ($config.StopOnError) {
                    Write-Host ""
                    Write-Fail "StopOnError ativado. Encerrando."
                    $i = $total
                }
            }
        }
    }

    if ($config.DelayMs -gt 0) { Start-Sleep -Milliseconds $config.DelayMs }
}

$totalTime = (Get-Date) - $inicio
$hh = [math]::Floor($totalTime.TotalHours)
$mm = $totalTime.Minutes
$ss = $totalTime.Seconds

Write-Host ""
Write-Host ""
Write-Host "  =============================================" -ForegroundColor Green
Write-Host "   PROCESSAMENTO CONCLUIDO"                     -ForegroundColor Green
Write-Host "  =============================================" -ForegroundColor Green
Write-Host ("  Total    : " + $total)    -ForegroundColor White
Write-Host ("  OK       : " + $ok)       -ForegroundColor Green
Write-Host ("  Erros    : " + $erros)    -ForegroundColor Red
Write-Host ("  Pulados  : " + $pulados)  -ForegroundColor Yellow
Write-Host ("  Tempo    : " + $hh + "h " + $mm + "min " + $ss + "s") -ForegroundColor White
Write-Host ("  Arquivo  : " + $config.CsvOutput) -ForegroundColor White
Write-Host ""

if ($erros -gt 0) {
    Write-Warn "Para reprocessar erros, execute reprocessar.bat"
    Write-Host ""
}

Read-Host "Pressione Enter para sair"
