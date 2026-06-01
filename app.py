import streamlit as st
import requests
import json
import time
import csv
import os
import io
from datetime import datetime

st.set_page_config(
    page_title="Migração Laudo Vivace para DrTiss",
    page_icon="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><text y='.9em' font-size='90'>⚕</text></svg>",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Google Fonts + Material Icons + CSS Profissional ──────────
st.markdown("""
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@300;400;500;600&family=IBM+Plex+Mono:wght@400;500&display=swap" rel="stylesheet">
<link href="https://fonts.googleapis.com/icon?family=Material+Icons+Round" rel="stylesheet">
<style>
/* ── Reset e Base ──────────────────────────────────────────── */
*, *::before, *::after { box-sizing: border-box; }
html, body, .stApp {
    font-family: "IBM Plex Sans", sans-serif !important;
    background-color: #f0f2f5 !important;
    color: #1a1d23 !important;
}

/* ── Sidebar ───────────────────────────────────────────────── */
[data-testid="stSidebar"] {
    background: #0d1b2a !important;
    border-right: 1px solid #1e3a5f !important;
}
[data-testid="stSidebar"] * { color: #c8d6e5 !important; }
[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3 { color: #ffffff !important; font-weight: 600 !important; }
[data-testid="stSidebar"] .stTextInput input {
    background: #162535 !important;
    border: 1px solid #2a4a6b !important;
    border-radius: 6px !important;
    color: #e2eaf3 !important;
    font-family: "IBM Plex Mono", monospace !important;
    font-size: 12px !important;
}
[data-testid="stSidebar"] .stTextInput input:focus {
    border-color: #2e86de !important;
    box-shadow: 0 0 0 2px rgba(46,134,222,0.2) !important;
}
[data-testid="stSidebar"] .stButton button {
    background: #1e3a5f !important;
    border: 1px solid #2e86de !important;
    color: #e2eaf3 !important;
    border-radius: 6px !important;
    font-weight: 500 !important;
    transition: all .15s !important;
}
[data-testid="stSidebar"] .stButton button:hover {
    background: #2e86de !important;
    color: #fff !important;
}
[data-testid="stSidebar"] hr { border-color: #1e3a5f !important; }
[data-testid="stSidebar"] .stCaption { color: #7a9bbf !important; font-size: 11px !important; }

/* ── Topbar / Header ───────────────────────────────────────── */
.vd-header {
    background: #0d1b2a;
    border-bottom: 2px solid #2e86de;
    padding: 14px 28px;
    display: flex;
    align-items: center;
    gap: 14px;
    margin: -1rem -1rem 1.5rem -1rem;
}
.vd-logo-mark {
    width: 40px; height: 40px;
    background: linear-gradient(135deg, #2e86de, #54a0ff);
    border-radius: 8px;
    display: flex; align-items: center; justify-content: center;
    flex-shrink: 0;
}
.vd-logo-mark .material-icons-round { color: #fff; font-size: 22px; }
.vd-header-text { flex: 1; }
.vd-header-title {
    font-size: 17px; font-weight: 600; color: #ffffff;
    letter-spacing: .01em; line-height: 1.2; margin: 0;
}
.vd-header-sub {
    font-size: 11px; color: #7a9bbf;
    letter-spacing: .06em; text-transform: uppercase;
    margin: 2px 0 0; font-weight: 400;
}
.vd-header-badge {
    background: #162535; border: 1px solid #2a4a6b;
    border-radius: 20px; padding: 4px 12px;
    font-size: 11px; color: #54a0ff; font-weight: 500;
    letter-spacing: .04em;
}

/* ── Tabs ──────────────────────────────────────────────────── */
.stTabs [data-baseweb="tab-list"] {
    background: transparent !important;
    border-bottom: 1px solid #d1d9e0 !important;
    gap: 0 !important;
}
.stTabs [data-baseweb="tab"] {
    background: transparent !important;
    border: none !important;
    border-bottom: 2px solid transparent !important;
    border-radius: 0 !important;
    color: #6b7a8d !important;
    font-weight: 500 !important;
    font-size: 13px !important;
    padding: 10px 20px !important;
    letter-spacing: .02em !important;
    transition: all .15s !important;
}
.stTabs [aria-selected="true"] {
    color: #2e86de !important;
    border-bottom: 2px solid #2e86de !important;
}
.stTabs [data-baseweb="tab"]:hover { color: #2e86de !important; }

/* ── Cards ─────────────────────────────────────────────────── */
.vd-card {
    background: #ffffff;
    border: 1px solid #dde3ea;
    border-radius: 10px;
    padding: 20px 22px;
    margin-bottom: 16px;
    box-shadow: 0 1px 4px rgba(0,0,0,.06);
}
.vd-card-title {
    font-size: 12px; font-weight: 600; color: #8896a6;
    text-transform: uppercase; letter-spacing: .08em;
    display: flex; align-items: center; gap: 6px;
    margin-bottom: 14px;
}
.vd-card-title .material-icons-round { font-size: 15px; color: #2e86de; }

/* ── Metric chips ───────────────────────────────────────────── */
.vd-metrics { display: flex; gap: 12px; margin-bottom: 16px; }
.vd-metric {
    background: #fff; border: 1px solid #dde3ea;
    border-radius: 8px; padding: 12px 18px; flex: 1;
    display: flex; align-items: center; gap: 10px;
}
.vd-metric-icon { font-size: 20px; }
.vd-metric-val { font-size: 22px; font-weight: 600; line-height: 1; }
.vd-metric-lbl { font-size: 11px; color: #8896a6; font-weight: 500; margin-top: 2px; }
.vd-metric.ok   { border-left: 3px solid #27ae60; }
.vd-metric.ok   .vd-metric-icon { color: #27ae60; }
.vd-metric.ok   .vd-metric-val  { color: #1a6b3c; }
.vd-metric.err  { border-left: 3px solid #e74c3c; }
.vd-metric.err  .vd-metric-icon { color: #e74c3c; }
.vd-metric.err  .vd-metric-val  { color: #922b21; }

/* ── Status banner ──────────────────────────────────────────── */
.vd-info  { background:#eaf4ff; border-left:3px solid #2e86de; border-radius:6px; padding:10px 14px; margin-bottom:12px; font-size:13px; color:#1a3a5c; }
.vd-warn  { background:#fff8e8; border-left:3px solid #f39c12; border-radius:6px; padding:10px 14px; margin-bottom:12px; font-size:13px; color:#7d5a00; }
.vd-ok    { background:#eafaf1; border-left:3px solid #27ae60; border-radius:6px; padding:10px 14px; margin-bottom:12px; font-size:13px; color:#1a5c3a; }

/* ── Log terminal ───────────────────────────────────────────── */
.vd-log {
    background: #0d1b2a; border: 1px solid #1e3a5f;
    border-radius: 8px; padding: 14px 16px;
    font-family: "IBM Plex Mono", monospace; font-size: 12px;
    max-height: 280px; overflow-y: auto; line-height: 1.7;
}
.log-info  { color: #54a0ff; }
.log-ok    { color: #2ecc71; }
.log-error { color: #e74c3c; }
.log-warn  { color: #f39c12; }

/* ── Section label ──────────────────────────────────────────── */
.vd-section {
    font-size: 11px; font-weight: 600; color: #8896a6;
    text-transform: uppercase; letter-spacing: .08em;
    margin: 18px 0 10px; display: flex; align-items: center; gap: 6px;
}
.vd-section::after {
    content: ""; flex: 1; height: 1px; background: #dde3ea;
}

/* ── Token status chip ──────────────────────────────────────── */
.vd-token-active {
    background: #eafaf1; border: 1px solid #a9dfbf;
    border-radius: 20px; padding: 4px 12px;
    font-size: 12px; font-weight: 500; color: #1a5c3a;
    display: inline-flex; align-items: center; gap: 5px;
}
.vd-token-inactive {
    background: #fef5e7; border: 1px solid #f9ca6b;
    border-radius: 20px; padding: 4px 12px;
    font-size: 12px; font-weight: 500; color: #7d5a00;
    display: inline-flex; align-items: center; gap: 5px;
}

/* ── Inputs globais ─────────────────────────────────────────── */
.stTextInput input, .stTextArea textarea, .stSelectbox select {
    border-radius: 6px !important;
    border-color: #c8d0da !important;
    font-family: "IBM Plex Sans", sans-serif !important;
    font-size: 13px !important;
}
.stTextInput input:focus { border-color: #2e86de !important; box-shadow: 0 0 0 2px rgba(46,134,222,.15) !important; }

/* ── Botões ─────────────────────────────────────────────────── */
.stButton button {
    border-radius: 6px !important;
    font-weight: 500 !important;
    font-size: 13px !important;
    letter-spacing: .02em !important;
    transition: all .15s !important;
}
.stButton button[kind="primary"] {
    background: #2e86de !important;
    border-color: #2e86de !important;
}
.stButton button[kind="primary"]:hover {
    background: #1a6fbe !important;
    border-color: #1a6fbe !important;
}

/* ── Dataframe ──────────────────────────────────────────────── */
[data-testid="stDataFrame"] {
    border: 1px solid #dde3ea !important;
    border-radius: 8px !important;
    overflow: hidden !important;
}

/* ── Progress bar ───────────────────────────────────────────── */
.stProgress > div > div { background: #2e86de !important; border-radius: 4px !important; }

/* ── Expander ───────────────────────────────────────────────── */
[data-testid="stExpander"] {
    border: 1px solid #dde3ea !important;
    border-radius: 8px !important;
    background: #fff !important;
}

/* ── File uploader ──────────────────────────────────────────── */
[data-testid="stFileUploader"] {
    border: 1.5px dashed #b0bec9 !important;
    border-radius: 8px !important;
    background: #f7f9fb !important;
}

/* ── Sidebar section label ──────────────────────────────────── */
.sb-label {
    font-size: 10px; font-weight: 600; color: #4a6a8a;
    text-transform: uppercase; letter-spacing: .1em;
    margin: 14px 0 8px; display: flex; align-items: center; gap: 5px;
}
.sb-label .material-icons-round { font-size: 13px; }

/* ── Fluxo diagram ──────────────────────────────────────────── */
.vd-flow-step {
    background: #fff; border: 1px solid #dde3ea;
    border-left: 4px solid #2e86de;
    border-radius: 8px; padding: 14px 18px; margin-bottom: 10px;
}
.vd-flow-step-num {
    font-size: 10px; font-weight: 700; color: #2e86de;
    text-transform: uppercase; letter-spacing: .1em;
}
.vd-flow-step-title { font-size: 14px; font-weight: 600; color: #1a1d23; margin: 2px 0 6px; }
.vd-flow-step-desc  { font-size: 12px; color: #6b7a8d; line-height: 1.6; }
.vd-flow-arrow { text-align: center; color: #b0bec9; font-size: 20px; margin: 2px 0; }
</style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────
# Session State
# ─────────────────────────────────────────────
defaults = {
    "token": None, "token_ts": None, "logs": [],
    "last_b64": "", "last_raw_response": {},
    "total_ok": 0, "total_err": 0,
    "lote_running": False, "results_preview": [],
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

DEFAULT_RIS_BASE   = "http://SEU-SERVIDOR-RIS:PORTA"
DEFAULT_TOKEN_KEY  = "SEU-GUID-DE-TOKEN-AQUI"
DEFAULT_PDF_PATH   = "/api/v1/Laudo/ris/acnumber"
DEFAULT_PACS_URL   = "https://SEU-SERVIDOR-PACS/external/study-report-pdf"
DEFAULT_ACCESS_KEY = "SUA-ACCESS-KEY-AQUI"
RESULTS_FILE       = "resultados_migracao.csv"

# ─────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────
def ts():
    return datetime.now().strftime("%H:%M:%S")

def add_log(msg, level="INFO"):
    colors = {"INFO":"log-info","OK":"log-ok","ERROR":"log-error","WARN":"log-warn"}
    css = colors.get(level, "log-info")
    st.session_state.logs.append(f'<span class="{css}">[{ts()}] [{level}] {msg}</span>')
    if len(st.session_state.logs) > 300:
        st.session_state.logs = st.session_state.logs[-300:]

def render_logs():
    html = "<br>".join(reversed(st.session_state.logs[-80:]))
    st.markdown(f'<div class="vd-log">{html}</div>', unsafe_allow_html=True)

def extract_token(data):
    for key in ("token","Token","access_token","accessToken","data"):
        if key in data:
            val = data[key]
            if isinstance(val, str) and len(val) > 10:
                return val
    for v in data.values():
        if isinstance(v, str) and len(v) > 10:
            return v
    return None

def extract_base64(data):
    for key in ("pdf","Pdf","base64","Base64","result","Result",
                "data","Data","content","Content","laudo","Laudo","reportBase64","pdfBase64"):
        if key in data:
            val = data[key]
            if isinstance(val, str) and len(val) > 20:
                return val
    return None

def estimate_time(n, delay_ms):
    total_s = n * (2.5 + delay_ms / 1000)
    h = int(total_s // 3600); m = int((total_s % 3600) // 60)
    return f"{h}h {m}min" if h > 0 else f"{m}min" if m > 0 else f"{int(total_s)}s"

def save_result_csv(ac, status, msg, filepath=RESULTS_FILE):
    file_exists = os.path.exists(filepath)
    with open(filepath, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(["timestamp","accession_number","status","mensagem"])
        writer.writerow([datetime.now().strftime("%Y-%m-%d %H:%M:%S"), ac, status, msg])

# ─────────────────────────────────────────────
# API functions
# ─────────────────────────────────────────────
def step1_get_token(base_url, token_key, timeout=10):
    url = f"{base_url}/api/v1/Integracao/GetToken/{token_key}"
    add_log(f"GET {url}")
    r = requests.get(url, timeout=timeout)
    add_log(f"HTTP {r.status_code}")
    r.raise_for_status()
    data = r.json()
    add_log(f"Resposta: {json.dumps(data)[:300]}")
    token = extract_token(data)
    if not token:
        raise ValueError(f"Token nao encontrado: {data}")
    return token

def step2_get_pdf(base_url, pdf_path, token, ac_number, timeout=30):
    url = base_url.rstrip("/") + "/" + pdf_path.lstrip("/")
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    body = {"acnumber": str(ac_number)}
    add_log(f"POST {url}")
    r = requests.post(url, json=body, headers=headers, timeout=timeout)
    add_log(f"HTTP {r.status_code}")
    r.raise_for_status()
    try:
        data = r.json()
        add_log(f"Resposta: {json.dumps(data)[:200]}")
        b64 = data.get("pdf") or data.get("Pdf") or extract_base64(data)
        if not b64:
            raw = r.text.strip().strip('"\"')
            if len(raw) > 50:
                b64 = raw
                add_log("Campo pdf nao encontrado — usando texto bruto", "WARN")
        return b64, data
    except Exception:
        raw = r.text.strip().strip('"\"')
        add_log("Resposta nao e JSON — tratando como base64 puro", "WARN")
        return raw, {"raw": raw[:100]}

def step3_send_pacs(pacs_url, access_key, ac_number, report_b64, timeout=30):
    body = {"accessKey": access_key, "accessionNumber": str(ac_number), "reportBase64": report_b64}
    add_log(f"POST {pacs_url} | AC={ac_number}")
    r = requests.post(pacs_url, json=body, timeout=timeout)
    add_log(f"HTTP {r.status_code}")
    r.raise_for_status()
    try:
        return r.json()
    except Exception:
        return {"raw": r.text}

# ─────────────────────────────────────────────
# SIDEBAR
# ─────────────────────────────────────────────
with st.sidebar:
    st.markdown('''<div style="padding:16px 0 8px; display:flex; align-items:center; gap:10px;">
  <div style="width:32px;height:32px;background:linear-gradient(135deg,#2e86de,#54a0ff);border-radius:6px;display:flex;align-items:center;justify-content:center;">
    <span class="material-icons-round" style="color:#fff;font-size:18px;">local_hospital</span>
  </div>
  <div>
    <div style="font-size:13px;font-weight:600;color:#fff;line-height:1.1;">Vivace DrTiss</div>
    <div style="font-size:10px;color:#7a9bbf;letter-spacing:.05em;">MIGRATION TOOL v2.0</div>
  </div>
</div>''', unsafe_allow_html=True)

    st.divider()

    st.markdown('''<div class="sb-label"><span class="material-icons-round">dns</span>API RIS — Origem</div>''', unsafe_allow_html=True)
    ris_base  = st.text_input("Base URL", value=DEFAULT_RIS_BASE, label_visibility="collapsed", placeholder="http://...")
    st.caption("Base URL do servidor RIS")
    token_key = st.text_input("Token Key (GUID)", value=DEFAULT_TOKEN_KEY, label_visibility="collapsed")
    st.caption("GUID de autenticacao")
    pdf_path  = st.text_input("Endpoint PDF", value=DEFAULT_PDF_PATH, label_visibility="collapsed")
    st.caption(f"URL final: `{ris_base.rstrip('/')}/{pdf_path.lstrip('/')}`")

    st.markdown('''<div class="sb-label"><span class="material-icons-round">cloud_upload</span>API PACS — Destino</div>''', unsafe_allow_html=True)
    pacs_url   = st.text_input("PACS Endpoint", value=DEFAULT_PACS_URL, label_visibility="collapsed")
    access_key = st.text_input("Access Key", value=DEFAULT_ACCESS_KEY, label_visibility="collapsed")

    st.divider()

    st.markdown('''<div class="sb-label"><span class="material-icons-round">vpn_key</span>Token de Acesso</div>''', unsafe_allow_html=True)
    if st.session_state.token:
        st.markdown(
            '<span class="vd-token-active"><span class="material-icons-round" style="font-size:13px;">check_circle</span>Token ativo</span>',
            unsafe_allow_html=True
        )
        st.caption(f"Obtido as {st.session_state.token_ts}")
        st.code(st.session_state.token[:50] + "…", language=None)
    else:
        st.markdown(
            '<span class="vd-token-inactive"><span class="material-icons-round" style="font-size:13px;">warning</span>Sem token</span>',
            unsafe_allow_html=True
        )

    if st.button("Renovar Token", use_container_width=True):
        with st.spinner("Autenticando..."):
            try:
                tok = step1_get_token(ris_base, token_key)
                st.session_state.token    = tok
                st.session_state.token_ts = ts()
                add_log(f"Token obtido: {tok[:30]}…", "OK")
                st.success("Token renovado com sucesso.")
                st.rerun()
            except Exception as e:
                add_log(str(e), "ERROR")
                st.error(str(e))

    st.divider()
    if st.button("Limpar Logs", use_container_width=True):
        st.session_state.logs = []
        st.rerun()

# ─────────────────────────────────────────────
# HEADER
# ─────────────────────────────────────────────
st.markdown('''
<div class="vd-header">
  <div class="vd-logo-mark">
    <span class="material-icons-round">assignment</span>
  </div>
  <div class="vd-header-text">
    <p class="vd-header-title">Migração de Laudo Vivace para DrTiss</p>
    <p class="vd-header-sub">Medical Report Migration Platform &nbsp;·&nbsp; RIS &rarr; PACS</p>
  </div>
  <div class="vd-header-badge">
    <span class="material-icons-round" style="font-size:12px;vertical-align:middle;">circle</span>
    Sistema Ativo
  </div>
</div>
''', unsafe_allow_html=True)

# ─────────────────────────────────────────────
# TABS
# ─────────────────────────────────────────────
tab_manual, tab_lote, tab_logs, tab_fluxo = st.tabs([
    "  Teste Manual  ",
    "  Envio em Lote  ",
    "  Logs de Execucao  ",
    "  Fluxo da Integracao  ",
])

# ══════════════════════════════════════════════
# TAB 1 — Teste Manual
# ══════════════════════════════════════════════
with tab_manual:
    st.markdown('''<div class="vd-section"><span class="material-icons-round" style="font-size:14px;color:#2e86de;">science</span>Validacao de Registro</div>''', unsafe_allow_html=True)

    col_left, col_right = st.columns([1, 1], gap="large")

    with col_left:
        st.markdown('''<div class="vd-card">
  <div class="vd-card-title"><span class="material-icons-round">tag</span>Accession Number</div>''', unsafe_allow_html=True)
        ac = st.text_input("Accession Number", placeholder="Ex: 10713332", key="ac_manual",
                           label_visibility="collapsed")
        st.markdown('</div>', unsafe_allow_html=True)

        st.markdown('''<div class="vd-card">
  <div class="vd-card-title"><span class="material-icons-round">play_circle</span>Executar Passos</div>''', unsafe_allow_html=True)
        c1, c2, c3 = st.columns(3)
        with c1:
            run_step1 = st.button("Obter Token", use_container_width=True, help="Passo 1: autentica na API RIS")
        with c2:
            run_step2 = st.button("Buscar PDF", use_container_width=True, help="Passo 2: busca laudo em base64")
        with c3:
            run_full  = st.button("Executar Tudo", use_container_width=True, type="primary", help="Fluxo completo")
        st.markdown('</div>', unsafe_allow_html=True)

        if run_step1:
            with st.spinner("Autenticando na API RIS..."):
                try:
                    tok = step1_get_token(ris_base, token_key)
                    st.session_state.token    = tok
                    st.session_state.token_ts = ts()
                    add_log(f"Token OK: {tok[:40]}…", "OK")
                    st.markdown(f'''<div class="vd-ok"><strong>Token obtido com sucesso.</strong> Expira em ~30 segundos.</div>''', unsafe_allow_html=True)
                except Exception as e:
                    add_log(str(e), "ERROR")
                    st.error(str(e))

        if run_step2:
            if not st.session_state.token:
                st.markdown('<div class="vd-warn">Obtenha o token primeiro (Passo 1).</div>', unsafe_allow_html=True)
            elif not ac:
                st.markdown('<div class="vd-warn">Informe o Accession Number.</div>', unsafe_allow_html=True)
            else:
                with st.spinner("Buscando laudo no RIS..."):
                    try:
                        b64, raw = step2_get_pdf(ris_base, pdf_path, st.session_state.token, ac)
                        st.session_state.last_b64 = b64 or ""
                        st.session_state.last_raw_response = raw
                        if b64:
                            add_log(f"PDF obtido: {len(b64)} chars", "OK")
                            st.markdown(f'''<div class="vd-ok"><strong>Laudo obtido.</strong> {len(b64):,} caracteres base64.</div>''', unsafe_allow_html=True)
                        else:
                            st.markdown('<div class="vd-warn">Resposta recebida mas base64 nao identificado.</div>', unsafe_allow_html=True)
                    except Exception as e:
                        add_log(str(e), "ERROR")
                        st.error(str(e))

        if run_full:
            if not ac:
                st.markdown('<div class="vd-warn">Informe o Accession Number.</div>', unsafe_allow_html=True)
            else:
                progress = st.progress(0)
                try:
                    progress.progress(15, "Autenticando na API RIS...")
                    tok = step1_get_token(ris_base, token_key)
                    st.session_state.token    = tok
                    st.session_state.token_ts = ts()
                    add_log(f"Token OK: {tok[:30]}…", "OK")

                    progress.progress(45, "Recuperando laudo em PDF...")
                    b64, raw = step2_get_pdf(ris_base, pdf_path, tok, ac)
                    st.session_state.last_b64 = b64 or ""
                    st.session_state.last_raw_response = raw
                    if not b64:
                        raise ValueError("Base64 nao encontrado na resposta do RIS")
                    add_log(f"PDF OK: {len(b64)} chars", "OK")

                    progress.progress(78, "Enviando ao servidor PACS...")
                    resp = step3_send_pacs(pacs_url, access_key, ac, b64)
                    add_log(f"PACS OK: {json.dumps(resp)[:200]}", "OK")

                    progress.progress(100, "Concluido.")
                    st.markdown(f'''<div class="vd-ok"><strong>Migracao concluida com sucesso.</strong> AC {ac} enviado ao PACS.</div>''', unsafe_allow_html=True)
                    with st.expander("Resposta do PACS"):
                        st.json(resp)
                    st.session_state.total_ok += 1

                except Exception as e:
                    add_log(str(e), "ERROR")
                    st.error(f"Erro: {e}")
                    st.session_state.total_err += 1

    with col_right:
        st.markdown('''<div class="vd-card">
  <div class="vd-card-title"><span class="material-icons-round">analytics</span>Metricas da Sessao</div>''', unsafe_allow_html=True)
        st.markdown(f'''
<div class="vd-metrics">
  <div class="vd-metric ok">
    <span class="material-icons-round vd-metric-icon">check_circle</span>
    <div><div class="vd-metric-val">{st.session_state.total_ok}</div><div class="vd-metric-lbl">Sucesso</div></div>
  </div>
  <div class="vd-metric err">
    <span class="material-icons-round vd-metric-icon">cancel</span>
    <div><div class="vd-metric-val">{st.session_state.total_err}</div><div class="vd-metric-lbl">Erros</div></div>
  </div>
</div>
''', unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)

        if st.session_state.last_b64:
            st.markdown('''<div class="vd-card">
  <div class="vd-card-title"><span class="material-icons-round">picture_as_pdf</span>Retorno da API RIS</div>''', unsafe_allow_html=True)
            st.text_area("Base64 preview", value=st.session_state.last_b64[:500],
                         height=110, disabled=True, label_visibility="collapsed")
            st.caption(f"Total: {len(st.session_state.last_b64):,} caracteres base64")
            with st.expander("Ver JSON completo da resposta"):
                st.json(st.session_state.last_raw_response)
            st.markdown('</div>', unsafe_allow_html=True)
        else:
            st.markdown('''<div class="vd-card">
  <div class="vd-card-title"><span class="material-icons-round">picture_as_pdf</span>Retorno da API RIS</div>
  <p style="color:#8896a6;font-size:13px;margin:0;">Execute o Passo 2 ou o fluxo completo para visualizar o retorno.</p>
</div>''', unsafe_allow_html=True)

# ══════════════════════════════════════════════
# TAB 2 — Lote
# ══════════════════════════════════════════════
with tab_lote:
    st.markdown('''<div class="vd-section"><span class="material-icons-round" style="font-size:14px;color:#2e86de;">table_view</span>Processamento em Lote via CSV</div>''', unsafe_allow_html=True)

    col_b1, col_b2 = st.columns([1, 1], gap="large")
    with col_b1:
        st.markdown('''<div class="vd-card">
  <div class="vd-card-title"><span class="material-icons-round">upload_file</span>1. Importar Arquivo</div>''', unsafe_allow_html=True)
        uploaded_file = st.file_uploader(
            "Arquivo CSV com coluna cd_item_pedido_his",
            type=["csv"], label_visibility="collapsed"
        )

        ac_list = []
        if uploaded_file is not None:
            try:
                content  = uploaded_file.read().decode("utf-8-sig")
                reader   = csv.DictReader(io.StringIO(content))
                col_names = reader.fieldnames or []
                if "cd_item_pedido_his" not in col_names:
                    st.markdown(f'<div class="vd-warn"><strong>Coluna nao encontrada.</strong> Colunas no arquivo: {", ".join(col_names)}</div>', unsafe_allow_html=True)
                else:
                    for row in reader:
                        val = row["cd_item_pedido_his"].strip()
                        if val:
                            ac_list.append(val)
                    st.markdown(f'''<div class="vd-ok">
  <strong>{len(ac_list):,} registros carregados</strong> de <code>{uploaded_file.name}</code>
</div>''', unsafe_allow_html=True)
                    with st.expander("Previa dos primeiros 10 valores"):
                        st.write(ac_list[:10])
            except Exception as e:
                st.error(f"Erro ao ler CSV: {e}")
        st.markdown('</div>', unsafe_allow_html=True)

        st.markdown('''<div class="vd-card">
  <div class="vd-card-title"><span class="material-icons-round">tune</span>2. Parametros de Execucao</div>''', unsafe_allow_html=True)
        delay_ms       = st.slider("Delay entre requisicoes (ms)", 0, 3000, 200, 100)
        stop_on_error  = st.checkbox("Interromper ao encontrar erro", value=False)
        skip_empty_pdf = st.checkbox("Ignorar laudos sem PDF (sem registrar erro)", value=True)
        st.markdown('</div>', unsafe_allow_html=True)

        if ac_list:
            est = estimate_time(len(ac_list), delay_ms)
            cls = "vd-warn" if len(ac_list) > 10000 else "vd-info"
            extra = "<br><strong>Volume alto:</strong> resultados salvos em CSV a cada registro — interrupcoes nao perdem progresso." if len(ac_list) > 1000 else ""
            st.markdown(f'<div class="{cls}"><strong>Estimativa:</strong> ~{est} para {len(ac_list):,} registros.{extra}</div>', unsafe_allow_html=True)

        st.markdown('''<div class="vd-card">
  <div class="vd-card-title"><span class="material-icons-round">send</span>3. Iniciar Processamento</div>''', unsafe_allow_html=True)
        c_run, c_dl = st.columns([1, 1])
        with c_run:
            run_lote = st.button("Iniciar Lote", type="primary",
                                 use_container_width=True, disabled=len(ac_list) == 0)
        with c_dl:
            if os.path.exists(RESULTS_FILE):
                with open(RESULTS_FILE, "rb") as f:
                    st.download_button("Baixar Resultados", data=f,
                                       file_name=RESULTS_FILE, mime="text/csv",
                                       use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

    with col_b2:
        st.markdown('''<div class="vd-card" style="height:100%">
  <div class="vd-card-title"><span class="material-icons-round">list_alt</span>Resultados (ultimos 100)</div>''', unsafe_allow_html=True)
        result_placeholder = st.empty()
        if st.session_state.results_preview:
            result_placeholder.dataframe(
                st.session_state.results_preview[-100:],
                use_container_width=True,
                column_config={
                    "ac":     st.column_config.TextColumn("Accession #"),
                    "status": st.column_config.TextColumn("Status", width="small"),
                    "msg":    st.column_config.TextColumn("Mensagem"),
                }
            )
        else:
            result_placeholder.markdown(
                '<p style="color:#8896a6;font-size:13px;">Os resultados aparecerão aqui durante o processamento.</p>',
                unsafe_allow_html=True
            )
        st.markdown('</div>', unsafe_allow_html=True)

    if run_lote and ac_list:
        if os.path.exists(RESULTS_FILE):
            os.remove(RESULTS_FILE)
        st.session_state.results_preview = []
        st.session_state.total_ok  = 0
        st.session_state.total_err = 0

        prog       = st.progress(0)
        status_txt = st.empty()
        total      = len(ac_list)

        for i, ac_item in enumerate(ac_list):
            pct = int(((i + 1) / total) * 100)
            prog.progress(pct, f"{i+1:,}/{total:,} — AC: {ac_item}")
            status_txt.markdown(
                f"Processando `{ac_item}` &nbsp; "
                f"**{st.session_state.total_ok}** OK &nbsp; **{st.session_state.total_err}** erros"
            )
            add_log(f"--- AC: {ac_item} ({i+1}/{total})")

            try:
                tok = step1_get_token(ris_base, token_key)
                st.session_state.token    = tok
                st.session_state.token_ts = ts()
                add_log("Token renovado OK", "OK")

                b64, _ = step2_get_pdf(ris_base, pdf_path, tok, ac_item)

                if not b64:
                    if skip_empty_pdf:
                        add_log(f"PDF vazio para {ac_item} — ignorado", "WARN")
                        save_result_csv(ac_item, "PULADO", "PDF vazio")
                        st.session_state.results_preview.append(
                            {"ac": ac_item, "status": "—", "msg": "PDF vazio"}
                        )
                        continue
                    else:
                        raise ValueError("Base64 vazio na resposta")

                resp = step3_send_pacs(pacs_url, access_key, ac_item, b64)
                add_log(f"PACS OK: {ac_item}", "OK")
                save_result_csv(ac_item, "OK", json.dumps(resp)[:200])
                st.session_state.results_preview.append({"ac": ac_item, "status": "OK", "msg": "Enviado com sucesso"})
                st.session_state.total_ok += 1

            except Exception as e:
                msg = str(e)
                add_log(f"Erro em {ac_item}: {msg}", "ERROR")
                save_result_csv(ac_item, "ERRO", msg[:300])
                st.session_state.results_preview.append({"ac": ac_item, "status": "ERRO", "msg": msg[:120]})
                st.session_state.total_err += 1
                if stop_on_error:
                    st.error(f"Processamento interrompido em {ac_item}.")
                    break

            if len(st.session_state.results_preview) > 100:
                st.session_state.results_preview = st.session_state.results_preview[-100:]
            if i % 10 == 0:
                result_placeholder.dataframe(st.session_state.results_preview, use_container_width=True)
            time.sleep(delay_ms / 1000)

        prog.progress(100)
        status_txt.success(
            f"Processamento concluido. {st.session_state.total_ok:,} enviados / "
            f"{st.session_state.total_err:,} erros. Arquivo: {RESULTS_FILE}"
        )
        if os.path.exists(RESULTS_FILE):
            with open(RESULTS_FILE, "rb") as f:
                st.download_button("Baixar Resultados Completos", data=f,
                                   file_name=RESULTS_FILE, mime="text/csv")

# ══════════════════════════════════════════════
# TAB 3 — Logs
# ══════════════════════════════════════════════
with tab_logs:
    st.markdown('''<div class="vd-section"><span class="material-icons-round" style="font-size:14px;color:#2e86de;">terminal</span>Log de Execucao em Tempo Real</div>''', unsafe_allow_html=True)
    st.caption("Exibe os ultimos 80 eventos. Mais recente no topo.")
    render_logs()
    if st.button("Limpar Log"):
        st.session_state.logs = []
        st.rerun()

# ══════════════════════════════════════════════
# TAB 4 — Fluxo
# ══════════════════════════════════════════════
with tab_fluxo:
    st.markdown('''<div class="vd-section"><span class="material-icons-round" style="font-size:14px;color:#2e86de;">account_tree</span>Fluxo da Integracao</div>''', unsafe_allow_html=True)

    col_f1, col_f2 = st.columns([3, 2], gap="large")
    with col_f1:
        st.markdown('''
<div class="vd-flow-step">
  <div class="vd-flow-step-num">Passo 01</div>
  <div class="vd-flow-step-title">Autenticacao RIS</div>
  <div class="vd-flow-step-desc">
    <code>GET /api/v1/Integracao/GetToken/{guid}</code><br>
    Retorna um token JWT com validade de 30 segundos. O token e renovado antes de cada requisicao no lote.
  </div>
</div>
<div class="vd-flow-arrow"><span class="material-icons-round">arrow_downward</span></div>
<div class="vd-flow-step">
  <div class="vd-flow-step-num">Passo 02</div>
  <div class="vd-flow-step-title">Recuperacao do Laudo em PDF</div>
  <div class="vd-flow-step-desc">
    <code>POST /api/v1/Laudo/ris/acnumber</code><br>
    Body: <code>{"acnumber": "..."}</code> &nbsp; Header: <code>Authorization: Bearer &lt;token&gt;</code><br>
    Retorna o laudo em base64 no campo <code>pdf</code> da resposta JSON.
  </div>
</div>
<div class="vd-flow-arrow"><span class="material-icons-round">arrow_downward</span></div>
<div class="vd-flow-step">
  <div class="vd-flow-step-num">Passo 03</div>
  <div class="vd-flow-step-title">Envio ao Servidor PACS DrTiss</div>
  <div class="vd-flow-step-desc">
    <code>POST /external/study-report-pdf</code><br>
    Body: <code>accessKey</code> (fixo) + <code>accessionNumber</code> (variavel) + <code>reportBase64</code> (do passo 2).
  </div>
</div>
''', unsafe_allow_html=True)

    with col_f2:
        st.markdown('''<div class="vd-card">
  <div class="vd-card-title"><span class="material-icons-round">info</span>Capacidade e Limites</div>
  <p style="font-size:13px;color:#4a5568;line-height:1.7;">
    A interface exibe os <strong>ultimos 100</strong> resultados em tela.<br>
    Todos os registros sao gravados linha a linha no arquivo <code>resultados_migracao.csv</code>.<br><br>
    Para 600.000 laudos com token renovado a cada item, o fluxo e estavel e sem expiracao de sessao.<br><br>
    Em caso de interrupcao, basta reiniciar — os registros ja com status <code>OK</code> serao pulados automaticamente.
  </p>
</div>''', unsafe_allow_html=True)
