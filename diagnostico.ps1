# =============================================================
#  DIAGNOSTICO - Testa token e endpoint PDF
#  Execute este script antes do lote para validar as chamadas
# =============================================================

$RisBaseUrl = "http://SEU-SERVIDOR-RIS:PORTA"
$TokenKey   = "SEU-GUID-DE-TOKEN-AQUI"
$PdfPath    = "/api/v1/Laudo/ris/acnumber"
$AcTest     = "SEU-AC-DE-TESTE"   # <-- coloque um AC Number valido para testar

Write-Host ""
Write-Host "  === DIAGNOSTICO RIS -> PACS ===" -ForegroundColor Cyan
Write-Host ""

# ── PASSO 1: Obter token e mostrar resposta bruta ─────────────
Write-Host "[1] Chamando GetToken..." -ForegroundColor Yellow
$tokenUrl = $RisBaseUrl + "/api/v1/Integracao/GetToken/" + $TokenKey
Write-Host "    URL: $tokenUrl" -ForegroundColor Gray

try {
    $tokenResp = Invoke-RestMethod -Uri $tokenUrl -Method Get -TimeoutSec 15
    Write-Host "    Resposta bruta:" -ForegroundColor Gray
    Write-Host ($tokenResp | ConvertTo-Json) -ForegroundColor White

    # Mostrar todos os campos e valores
    Write-Host ""
    Write-Host "    Campos encontrados:" -ForegroundColor Gray
    foreach ($prop in $tokenResp.PSObject.Properties) {
        $preview = if ($prop.Value -is [string] -and $prop.Value.Length -gt 60) {
            $prop.Value.Substring(0, 60) + "..."
        } else {
            [string]$prop.Value
        }
        Write-Host ("    - " + $prop.Name + " = " + $preview) -ForegroundColor Cyan
    }
} catch {
    Write-Host ("    ERRO: " + $_) -ForegroundColor Red
    Read-Host "Pressione Enter para sair"
    exit 1
}

# Extrai token (tenta campos comuns)
$token = $null
foreach ($field in @("token","Token","access_token","accessToken","data")) {
    if ($tokenResp.PSObject.Properties[$field]) {
        $val = $tokenResp.$field
        if ($val -and $val.Length -gt 10) { $token = $val; break }
    }
}
if (-not $token) {
    foreach ($prop in $tokenResp.PSObject.Properties) {
        if ($prop.Value -is [string] -and $prop.Value.Length -gt 10) {
            $token = $prop.Value; break
        }
    }
}

if (-not $token) {
    Write-Host ""
    Write-Host "  [!!] Nao foi possivel extrair o token automaticamente." -ForegroundColor Red
    Write-Host "       Copie o nome do campo correto da resposta acima e" -ForegroundColor Yellow
    Write-Host "       informe abaixo (ex: token, Token, access_token):"  -ForegroundColor Yellow
    $campoManual = Read-Host "  Campo do token"
    if ($tokenResp.PSObject.Properties[$campoManual]) {
        $token = $tokenResp.$campoManual
    } else {
        Write-Host "  Campo nao encontrado." -ForegroundColor Red
        Read-Host "Pressione Enter para sair"
        exit 1
    }
}

Write-Host ""
Write-Host "  [OK] Token extraido!" -ForegroundColor Green
Write-Host ("       Campo usado: token") -ForegroundColor Gray
Write-Host ("       Valor (60 chars): " + $token.Substring(0, [math]::Min(60, $token.Length)) + "...") -ForegroundColor Gray

# ── PASSO 2: Chamar endpoint PDF ──────────────────────────────
Write-Host ""
Write-Host "[2] Chamando endpoint PDF..." -ForegroundColor Yellow
$pdfUrl  = $RisBaseUrl.TrimEnd("/") + "/" + $PdfPath.TrimStart("/")
$headers = @{ Authorization = "Bearer " + $token }
$body    = '{"acnumber":"' + $AcTest + '"}'

Write-Host "    URL    : $pdfUrl" -ForegroundColor Gray
Write-Host "    Body   : $body" -ForegroundColor Gray
Write-Host ("    Header : Authorization: Bearer " + $token.Substring(0, [math]::Min(30,$token.Length)) + "...") -ForegroundColor Gray
Write-Host ""

try {
    $pdfResp = Invoke-RestMethod -Uri $pdfUrl -Method Post -Headers $headers `
                -Body $body -ContentType "application/json" -TimeoutSec 30
    Write-Host "  [OK] Resposta recebida!" -ForegroundColor Green
    Write-Host ""
    Write-Host "    Campos na resposta:" -ForegroundColor Gray
    foreach ($prop in $pdfResp.PSObject.Properties) {
        $preview = if ($prop.Value -is [string] -and $prop.Value.Length -gt 80) {
            "[BASE64 - " + $prop.Value.Length + " chars] " + $prop.Value.Substring(0,40) + "..."
        } else {
            [string]$prop.Value
        }
        Write-Host ("    - " + $prop.Name + " = " + $preview) -ForegroundColor Cyan
    }
} catch {
    $errDetail = $_.Exception.Response
    Write-Host ("  [XX] ERRO: " + $_) -ForegroundColor Red
    if ($errDetail) {
        $statusCode = [int]$errDetail.StatusCode
        Write-Host ("       HTTP Status: " + $statusCode) -ForegroundColor Red
        if ($statusCode -eq 401) {
            Write-Host ""
            Write-Host "  Possiveis causas do 401:" -ForegroundColor Yellow
            Write-Host "  - O formato do header pode ser diferente (ex: sem 'Bearer')" -ForegroundColor Yellow
            Write-Host "  - O campo do token extraido esta errado" -ForegroundColor Yellow
            Write-Host "  - A API exige outro tipo de autenticacao" -ForegroundColor Yellow
            Write-Host ""
            Write-Host "  Token enviado (completo):" -ForegroundColor Yellow
            Write-Host $token -ForegroundColor White
        }
    }
}

Write-Host ""
Read-Host "Pressione Enter para sair"
