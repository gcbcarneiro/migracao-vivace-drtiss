# Migração de Laudo Vivace para DrTiss

Ferramenta de migração de laudos médicos entre sistemas RIS e PACS via API REST.
Disponível em duas versões: **interface web** (Streamlit) e **script de linha de comando** (PowerShell).

---

## Índice

- [Visão Geral](#visão-geral)
- [Fluxo da Integração](#fluxo-da-integração)
- [Versão Web (Streamlit)](#versão-web-streamlit)
- [Versão PowerShell](#versão-powershell)
- [Configuração](#configuração)
- [Estrutura do Projeto](#estrutura-do-projeto)
- [Requisitos](#requisitos)

---

## Visão Geral

Esta ferramenta realiza a migração automática de laudos em PDF do sistema RIS (Vivace) para o servidor PACS (DrTiss), executando três passos sequenciais para cada registro:

1. Autenticação na API RIS e obtenção de token (renovado a cada requisição)
2. Recuperação do laudo em base64 via Accession Number
3. Envio do laudo ao servidor PACS

Suporta processamento em lote a partir de arquivo CSV com centenas de milhares de registros, com registro de resultados, retomada automática de interrupções e reprocessamento de erros.

---

## Fluxo da Integração

```
┌─────────────────────────────────────────────────────────────┐
│  PASSO 1 — Autenticação                                     │
│  GET /api/v1/Integracao/GetToken/{guid}                     │
│  → Retorna token com validade de ~30 segundos               │
│    Token renovado a cada registro para evitar expiração     │
└──────────────────────┬──────────────────────────────────────┘
                       ↓
┌─────────────────────────────────────────────────────────────┐
│  PASSO 2 — Recuperação do Laudo                             │
│  POST /api/v1/Laudo/ris/acnumber                            │
│  Headers: Authorization: Bearer <token>                     │
│  Body:    { "acnumber": "..." }                             │
│  → Retorna campo "pdf" com o laudo codificado em base64     │
└──────────────────────┬──────────────────────────────────────┘
                       ↓
┌─────────────────────────────────────────────────────────────┐
│  PASSO 3 — Envio ao PACS                                    │
│  POST /external/study-report-pdf                            │
│  Body: {                                                    │
│    "accessKey":       "...",   ← fixo por cliente           │
│    "accessionNumber": "...",   ← variável (do CSV)          │
│    "reportBase64":    "..."    ← base64 do Passo 2          │
│  }                                                          │
└─────────────────────────────────────────────────────────────┘
```

---

## Versão Web (Streamlit)

Interface gráfica no navegador para testes manuais e envio em lote.

### Instalação

```bash
pip install -r requirements.txt
```

### Execução

```bash
streamlit run app.py
```

Acesse `http://localhost:8501` no navegador.

### Funcionalidades

| Aba | Descrição |
|-----|-----------|
| **Teste Manual** | Testa o fluxo completo para um único Accession Number com inspeção de cada etapa |
| **Envio em Lote** | Importa CSV com coluna `cd_item_pedido_his` e processa em massa |
| **Logs de Execução** | Terminal com histórico colorido de todas as chamadas HTTP |
| **Fluxo da Integração** | Documentação visual do fluxo e informações de capacidade |

### Configuração via Sidebar

Todos os parâmetros são editáveis na barra lateral sem necessidade de alterar o código:

- **Base URL RIS** — endereço do servidor de origem
- **Token Key (GUID)** — identificador para autenticação
- **Endpoint PDF** — caminho do endpoint de laudos (configurável por cliente)
- **PACS Endpoint** — URL do servidor de destino
- **Access Key** — chave de acesso ao PACS

---

## Versão PowerShell

Script leve para execução em servidores Windows sem interface gráfica, ideal para volumes altos (100k+ registros).

### Execução

```powershell
# Via terminal
powershell -ExecutionPolicy Bypass -File migracao.ps1

# Ou duplo-clique em:
executar.bat
```

### Configuração

Edite o bloco `$config` no topo do arquivo `migracao.ps1`:

```powershell
$config = @{
    RisBaseUrl    = "http://SEU-SERVIDOR-RIS:PORTA"
    TokenKey      = "SEU-GUID-DE-TOKEN-AQUI"
    PdfPath       = "/api/v1/Laudo/ris/acnumber"
    PacsUrl       = "https://SEU-SERVIDOR-PACS/external/study-report-pdf"
    AccessKey     = "SUA-ACCESS-KEY-AQUI"
    CsvInput      = ".\laudos.csv"       # arquivo de entrada
    CsvDelimiter  = ","                  # separador do CSV
    CsvOutput     = ".\resultados_migracao.csv"
    DelayMs       = 0                    # delay entre requisições (ms)
    StopOnError   = $false              # parar no primeiro erro
    SkipEmptyPdf  = $true               # ignorar laudos sem PDF
    TimeoutSec    = 30                  # timeout HTTP
    RetryCount    = 2                   # tentativas extras por falha
    RetryDelayMs  = 1500                # espera entre tentativas
}
```

### Arquivo CSV de entrada

O arquivo deve conter obrigatoriamente a coluna `cd_item_pedido_his`:

```csv
cd_item_pedido_his
10713332
10713333
10713334
```

O separador pode ser configurado via `CsvDelimiter` (padrão: `,`).

### Retomada automática

Ao ser interrompido (Ctrl+C, queda de energia, etc.), o script retoma de onde parou na próxima execução. Registros com status `OK` no arquivo de saída são automaticamente ignorados.

### Reprocessar erros

```powershell
# Gera laudos_reprocessar.csv com os registros que falharam
.\reprocessar.bat
```

Altere `CsvInput` em `migracao.ps1` para `.\laudos_reprocessar.csv` e execute novamente.

---

## Configuração

### Variáveis por cliente

Cada cliente possui URLs e chaves distintas. Os campos a configurar são:

| Campo | Descrição | Onde configurar |
|-------|-----------|-----------------|
| `RisBaseUrl` / Base URL RIS | Endereço do servidor RIS do cliente | Sidebar (web) ou `$config` (PS) |
| `TokenKey` | GUID de autenticação fornecido pelo cliente | Sidebar (web) ou `$config` (PS) |
| `PdfPath` | Caminho do endpoint de laudos | Sidebar (web) ou `$config` (PS) |
| `PacsUrl` | URL do servidor PACS de destino | Sidebar (web) ou `$config` (PS) |
| `AccessKey` | Chave de acesso ao PACS | Sidebar (web) ou `$config` (PS) |

> **Segurança:** nunca versione arquivos com tokens ou chaves reais.
> Utilize variáveis de ambiente ou um arquivo `.env` (não commitado) para ambientes de produção.

---

## Estrutura do Projeto

```
📁 migracao-vivace-drtiss/
├── 📄 app.py                    ← Aplicação web (Streamlit)
├── 📄 migracao.ps1              ← Script PowerShell (lote / servidor)
├── 📄 requirements.txt          ← Dependências Python
├── 📄 .gitignore                ← Arquivos ignorados pelo Git
└── 📄 README.md                 ← Esta documentação
```

---

## Requisitos

### Versão Web

| Requisito | Versão mínima |
|-----------|---------------|
| Python | 3.9+ |
| streamlit | 1.35.0+ |
| requests | 2.31.0+ |

### Versão PowerShell

| Requisito | Versão mínima |
|-----------|---------------|
| Windows | 10 / Server 2016 |
| PowerShell | 5.1+ |
| Sem dependências externas | — |

---

## Notas de Capacidade

- O token da API RIS expira em aproximadamente **30 segundos** — o sistema renova automaticamente antes de cada registro
- A versão web exibe os **últimos 100 resultados** em tela; todos os registros são persistidos no CSV
- Em caso de interrupção, a retomada é automática: registros com `OK` no CSV de saída são pulados
- Para volumes acima de 50.000 registros, recomenda-se a **versão PowerShell** por consumir menos memória

---

## Licença

Uso interno. Todos os direitos reservados.
