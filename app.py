"""
Dashboard Paysandu Analytics (Streamlit).

Rodar:  streamlit run app.py
Dados:  data/fato_partidas.csv  (gerado por montar_base.py)
Tema:   .streamlit/config.toml  +  CSS abaixo (cores do Paysandu)
"""

import base64
from html import escape
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

RAIZ = Path(__file__).parent
ARQUIVO = RAIZ / "data" / "fato_partidas.csv"
ESCUDO = RAIZ / "assets" / "paysandu.png"
AUTOR = "Árisson Rodrigues"
GITHUB = "https://github.com/ArissonSilva13"
REPOSITORIO = "https://github.com/ArissonSilva13/paysandu-analytics"
MIN_JOGOS = 5  # amostra mínima para exibir uma média de estatística

# ---------------------------------------------------------------------------
# Cores do Paysandu (celeste tirado do próprio escudo) + paleta dos gráficos
# ---------------------------------------------------------------------------
CELESTE = "#0076bc"       # cor do escudo = série "Paysandu" nos gráficos
CELESTE_ESCURO = "#0a4f86"
MARINHO = "#0b2540"       # texto principal
ADVERSARIO = "#f47230"    # série 2 (validada contra o celeste p/ daltonismo)
COR_RESULTADO = {"V": "#0aac23", "E": "#9c9c9c", "D": "#dc3c3d"}
NOME_RESULTADO = {"V": "Vitória", "E": "Empate", "D": "Derrota"}
TINTA_2 = "#5b6b7c"
GRADE = "#e6edf3"
EIXO = "#c5d1dc"

st.set_page_config(
    page_title="Paysandu Analytics",
    page_icon=str(ESCUDO) if ESCUDO.exists() else "⚽",
    layout="wide",
)


def imagem_base64(caminho: Path) -> str:
    return base64.b64encode(caminho.read_bytes()).decode() if caminho.exists() else ""


ESCUDO_B64 = imagem_base64(ESCUDO)

# ---------------------------------------------------------------------------
# CSS: fundo, cabeçalho, cartões
# ---------------------------------------------------------------------------
st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@600;700;800&display=swap');

/* Fundo da página: celeste suave descendo para o branco */
.stApp {{
    background:
        radial-gradient(1200px 500px at 85% -10%, rgba(0,118,188,.16), transparent 60%),
        linear-gradient(180deg, #e3f0f9 0%, #f4f9fd 35%, #ffffff 100%);
}}
.block-container {{ padding-top: 1.6rem; max-width: 1400px; }}
header[data-testid="stHeader"] {{ background: transparent; }}

/* Títulos em fonte "de placar" */
h1, h2, h3, .hero-titulo, .kpi-valor {{ font-family: 'Barlow Condensed', system-ui, sans-serif !important; }}
h3 {{ color: {MARINHO}; letter-spacing: .3px; }}

/* Cabeçalho (hero) com listras diagonais discretas */
.hero {{
    position: relative; overflow: hidden;
    display: flex; align-items: center; gap: 28px;
    padding: 26px 32px; border-radius: 22px; color: #fff;
    background:
        repeating-linear-gradient(115deg, rgba(255,255,255,.06) 0 26px, transparent 26px 52px),
        linear-gradient(120deg, {CELESTE} 0%, {CELESTE_ESCURO} 100%);
    box-shadow: 0 14px 34px rgba(0,79,134,.28);
    margin-bottom: 18px;
}}
.hero img.escudo {{ width: 118px; height: 118px; filter: drop-shadow(0 6px 14px rgba(0,0,0,.30)); }}
.hero-sup {{ font-size: 13px; letter-spacing: 3px; text-transform: uppercase; opacity: .85; font-weight: 600; }}
.hero-titulo {{ font-size: 54px; line-height: 1; font-weight: 800; margin: 2px 0 6px; }}
.hero-sub {{ font-size: 14px; opacity: .9; }}
.hero-direita {{ margin-left: auto; text-align: center; }}
.hero-direita .rotulo {{ font-size: 12px; letter-spacing: 2px; text-transform: uppercase; opacity: .85; margin-bottom: 8px; }}
.ultimos {{ display: flex; gap: 10px; }}
.jogo {{ display: flex; flex-direction: column; align-items: center; gap: 6px; }}
.jogo .bola {{
    width: 48px; height: 48px; border-radius: 50%; background: #fff;
    display: flex; align-items: center; justify-content: center;
    box-shadow: 0 4px 10px rgba(0,0,0,.18);
}}
.jogo .bola img {{ width: 34px; height: 34px; object-fit: contain; }}
.jogo .bola span {{ color: {MARINHO}; font-weight: 700; font-size: 13px; }}
.selo {{
    min-width: 26px; padding: 2px 8px; border-radius: 999px; font-size: 12px; font-weight: 700;
    color: #fff; border: 2px solid rgba(255,255,255,.85);
}}

/* Indicadores */
.kpis {{ display: grid; grid-template-columns: repeat(5, 1fr); gap: 14px; margin-bottom: 8px; }}
.kpi {{
    background: #fff; border-radius: 16px; padding: 16px 18px 14px;
    border-top: 4px solid {CELESTE};
    box-shadow: 0 6px 18px rgba(11,37,64,.07);
}}
.kpi-rotulo {{ font-size: 12px; letter-spacing: 1.5px; text-transform: uppercase; color: {TINTA_2}; font-weight: 600; }}
.kpi-valor {{ font-size: 40px; font-weight: 700; color: {MARINHO}; line-height: 1.1; margin-top: 4px; }}
.kpi-extra {{ font-size: 12px; color: {TINTA_2}; }}

/* Cartões brancos em volta dos gráficos (containers com key="card_...") */
div[class*="st-key-card"] {{
    background: #fff; border-radius: 18px; padding: 18px 20px 10px;
    box-shadow: 0 6px 18px rgba(11,37,64,.07);
    border: 1px solid rgba(0,118,188,.08);
}}

/* Abas em formato de pílula */
.stTabs [role="tablist"] {{ gap: 8px; border-bottom: none !important; margin-bottom: 6px; }}
.stTabs [data-testid="stTab"] {{
    background: #fff; border-radius: 999px; padding: 8px 20px; height: auto;
    border: 1px solid rgba(0,118,188,.22); box-shadow: 0 2px 6px rgba(11,37,64,.05);
}}
.stTabs [data-testid="stTab"] p {{ font-weight: 600; color: {MARINHO}; }}
.stTabs [data-testid="stTab"][aria-selected="true"] {{ background: {CELESTE}; border-color: {CELESTE}; }}
.stTabs [data-testid="stTab"][aria-selected="true"] p {{ color: #fff; }}
.stTabs [role="tablist"] > :not([data-testid="stTab"]) {{ display: none !important; }}  /* sublinhado padrão */

/* Etiquetas das competições na barra lateral: brancas com texto celeste */
section[data-testid="stSidebar"] [data-tag] {{ background: #fff !important; }}
section[data-testid="stSidebar"] [data-tag] span,
section[data-testid="stSidebar"] [data-tag] button {{ color: {CELESTE} !important; }}

/* Barra lateral: escudo no topo */
.lateral-escudo {{ text-align: center; margin: -10px 0 12px; }}
.lateral-escudo img {{ width: 92px; filter: drop-shadow(0 4px 10px rgba(0,0,0,.25)); }}
.lateral-escudo div {{ font-family: 'Barlow Condensed', sans-serif; font-size: 22px; font-weight: 700; letter-spacing: 1px; }}

/* Autoria: cartão na barra lateral e rodapé */
.autoria {{
    margin-top: 18px; padding: 14px 16px; border-radius: 14px;
    background: rgba(255,255,255,.12); border: 1px solid rgba(255,255,255,.25);
    font-size: 13px; line-height: 1.5;
}}
.autoria .nome {{ font-family: 'Barlow Condensed', sans-serif; font-size: 20px; font-weight: 700; letter-spacing: .5px; }}
.autoria a {{ color: #fff !important; text-decoration: underline; text-underline-offset: 3px; }}
.rodape {{
    margin-top: 28px; padding: 18px 0 6px; border-top: 1px solid rgba(0,118,188,.18);
    text-align: center; font-size: 13px; color: {TINTA_2};
}}
.rodape strong {{ color: {MARINHO}; }}
.rodape a {{ color: {CELESTE} !important; font-weight: 600; text-decoration: none; }}

@media (max-width: 900px) {{
    .kpis {{ grid-template-columns: repeat(2, 1fr); }}
    .hero {{ flex-wrap: wrap; }}
    .hero-direita {{ margin-left: 0; }}
}}
</style>
""", unsafe_allow_html=True)


def estilo(fig: go.Figure, altura: int = 340) -> go.Figure:
    """Visual padrão dos gráficos: fundo transparente (o cartão é branco), grade discreta."""
    fig.update_layout(
        height=altura,
        margin=dict(l=8, r=8, t=8, b=8),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="system-ui, -apple-system, Segoe UI, sans-serif", color=TINTA_2, size=13),
        hoverlabel=dict(bgcolor="#ffffff", font_color=MARINHO, bordercolor=GRADE),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, title=None),
        bargap=0.25,
    )
    fig.update_xaxes(showgrid=False, linecolor=EIXO, ticks="", zeroline=False)
    fig.update_yaxes(gridcolor=GRADE, linecolor=EIXO, zeroline=False)
    return fig


@st.cache_data
def carregar() -> pd.DataFrame:
    df = pd.read_csv(ARQUIVO, parse_dates=["Data"])
    df["Pontos"] = df["Resultado"].map({"V": 3, "E": 1, "D": 0})
    df["Saldo"] = df["Gols_Pro"] - df["Gols_Contra"]
    df["Placar"] = df["Gols_Pro"].astype(str) + "–" + df["Gols_Contra"].astype(str)
    return df


def aproveitamento(df: pd.DataFrame) -> float:
    return 100 * df["Pontos"].sum() / (3 * len(df)) if len(df) else 0.0


def num_br(x: float, casas: int = 2) -> str:
    return f"{x:.{casas}f}".replace(".", ",")


def bola_adversario(jogo) -> str:
    """Escudo do adversário num círculo; sem escudo, as iniciais."""
    url = jogo.Escudo_Adversario
    if isinstance(url, str) and url.startswith("http"):
        return f'<img src="{escape(url)}" alt="">'
    return f"<span>{escape(jogo.Adversario[:3].upper())}</span>"


if not ARQUIVO.exists():
    st.error("Arquivo data/fato_partidas.csv não encontrado. Rode `python montar_base.py` primeiro.")
    st.stop()

base = carregar()

# ---------------------------------------------------------------------------
# Barra lateral: escudo + filtros
# ---------------------------------------------------------------------------
if ESCUDO_B64:
    st.sidebar.markdown(
        f'<div class="lateral-escudo"><img src="data:image/png;base64,{ESCUDO_B64}">'
        f"<div>PAYSANDU ANALYTICS</div></div>",
        unsafe_allow_html=True,
    )
temporadas = sorted(base["Temporada"].unique(), reverse=True)
temporada = st.sidebar.selectbox("Temporada", temporadas, index=0)

df_temp = base[base["Temporada"] == temporada]
competicoes = sorted(df_temp["Competicao"].unique())
comp_sel = st.sidebar.multiselect("Competição", competicoes, default=competicoes)
mando_sel = st.sidebar.radio("Mando", ["Todos", "Casa", "Fora"], horizontal=True)

df = df_temp[df_temp["Competicao"].isin(comp_sel)]
if mando_sel != "Todos":
    df = df[df["Mando"] == mando_sel]
df = df.sort_values("Data").reset_index(drop=True)

st.sidebar.caption(
    f"Fonte: {', '.join(sorted(df_temp['Fonte'].unique()))}. "
    "Estatísticas de jogo (posse, chutes) não existem para todas as partidas."
)
st.sidebar.markdown(f"""
<div class="autoria">
  Desenvolvido por<br><span class="nome">{AUTOR}</span><br>
  <a href="{GITHUB}" target="_blank">GitHub</a> · <a href="{REPOSITORIO}" target="_blank">Código do projeto</a>
</div>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Cabeçalho (hero): escudo, temporada e últimos 5 jogos
# ---------------------------------------------------------------------------
ultimos_html = ""
for jogo in df.tail(5).itertuples():
    dica = escape(f"{jogo.Data:%d/%m} · {jogo.Adversario} ({jogo.Mando}) {jogo.Placar} · {jogo.Competicao}")
    ultimos_html += (
        f'<div class="jogo" title="{dica}"><div class="bola">{bola_adversario(jogo)}</div>'
        f'<div class="selo" style="background:{COR_RESULTADO[jogo.Resultado]}">{jogo.Resultado}</div></div>'
    )

escudo_html = f'<img class="escudo" src="data:image/png;base64,{ESCUDO_B64}">' if ESCUDO_B64 else ""
st.markdown(f"""
<div class="hero">
  {escudo_html}
  <div>
    <div class="hero-sup">Paysandu Sport Club · Belém-PA</div>
    <div class="hero-titulo">Temporada {temporada}</div>
    <div class="hero-sub">{escape(" · ".join(comp_sel)) if comp_sel else "Nenhuma competição selecionada"}</div>
  </div>
  <div class="hero-direita">
    <div class="rotulo">Últimos jogos</div>
    <div class="ultimos">{ultimos_html}</div>
  </div>
</div>
""", unsafe_allow_html=True)

if df.empty:
    st.info("Nenhum jogo com esses filtros.")
    st.stop()

# ---------------------------------------------------------------------------
# Indicadores
# ---------------------------------------------------------------------------
v, e, d = [(df["Resultado"] == r).sum() for r in "VED"]
pontos = int(df["Pontos"].sum())
kpis = [
    ("Jogos", len(df), f"{(df.Mando == 'Casa').sum()} em casa · {(df.Mando == 'Fora').sum()} fora"),
    ("Aproveitamento", f"{aproveitamento(df):.0f}%", f"{pontos} de {3 * len(df)} pontos"),
    ("Campanha", f"{v}-{e}-{d}", "vitórias · empates · derrotas"),
    ("Gols pró / jogo", num_br(df["Gols_Pro"].mean()), f"{int(df['Gols_Pro'].sum())} gols marcados"),
    ("Gols contra / jogo", num_br(df["Gols_Contra"].mean()), f"{int(df['Gols_Contra'].sum())} gols sofridos"),
]
st.markdown(
    '<div class="kpis">' + "".join(
        f'<div class="kpi"><div class="kpi-rotulo">{r}</div><div class="kpi-valor">{val}</div>'
        f'<div class="kpi-extra">{extra}</div></div>' for r, val, extra in kpis
    ) + "</div>",
    unsafe_allow_html=True,
)

aba_visao, aba_desempenho, aba_jogos = st.tabs(["Visão geral", "Estatísticas de jogo", "Jogos"])

# ---------------------------------------------------------------------------
# Aba 1: visão geral
# ---------------------------------------------------------------------------
with aba_visao:
    with st.container(key="card_jogo_a_jogo"):
        st.subheader("Jogo a jogo")
        st.caption("Saldo de gols de cada partida. Passe o mouse para ver adversário e placar.")
        fig = go.Figure()
        for r in "VED":
            parte = df[df["Resultado"] == r]
            fig.add_bar(
                x=parte["Data"],
                # empate tem saldo 0: desenhamos uma barra mínima para ele aparecer
                y=parte["Saldo"].where(parte["Saldo"] != 0, 0.15),
                name=NOME_RESULTADO[r],
                marker=dict(color=COR_RESULTADO[r], cornerradius=4),
                customdata=parte[["Adversario", "Placar", "Competicao", "Mando"]],
                hovertemplate="%{x|%d/%m/%Y}<br><b>%{customdata[0]}</b> (%{customdata[3]})"
                              "<br>%{customdata[1]} · %{customdata[2]}<extra></extra>",
            )
        fig.update_yaxes(title="Saldo de gols", dtick=1)
        fig.update_xaxes(tickformat="%m/%Y")
        st.plotly_chart(estilo(fig, 300), width="stretch")

    col_a, col_b = st.columns(2)

    with col_a, st.container(key="card_forma"):
        st.subheader("Forma recente")
        st.caption(f"Aproveitamento nos últimos 5 jogos (média móvel). "
                   f"Pontilhado = média do recorte ({aproveitamento(df):.0f}%).")
        janela = df["Pontos"].rolling(5, min_periods=1)
        forma = df.assign(Forma=100 * janela.sum() / (3 * janela.count()))
        fig = go.Figure(go.Scatter(
            x=forma["Data"], y=forma["Forma"], mode="lines+markers",
            line=dict(color=CELESTE, width=2, shape="spline", smoothing=0.6),
            marker=dict(size=8, line=dict(color="#ffffff", width=2)),
            fill="tozeroy", fillcolor="rgba(0,118,188,.08)",
            customdata=forma[["Adversario", "Placar"]],
            hovertemplate="%{x|%d/%m/%Y} · %{customdata[0]} %{customdata[1]}"
                          "<br>Forma: %{y:.0f}%<extra></extra>",
            showlegend=False,
        ))
        fig.add_hline(y=aproveitamento(df), line=dict(color=EIXO, dash="dot", width=1))
        fig.update_yaxes(range=[-5, 105], ticksuffix="%")
        fig.update_xaxes(tickformat="%m/%Y")
        st.plotly_chart(estilo(fig), width="stretch")

    with col_b, st.container(key="card_competicao"):
        st.subheader("Aproveitamento por competição")
        st.caption("Pontos conquistados sobre os disputados.")
        por_comp = (df.groupby("Competicao")
                      .apply(lambda g: pd.Series({
                          "Aprov": aproveitamento(g), "Jogos": len(g),
                          "VED": "-".join(str((g.Resultado == r).sum()) for r in "VED")}),
                          include_groups=False)
                      .sort_values("Aprov"))
        fig = go.Figure(go.Bar(
            x=por_comp["Aprov"], y=por_comp.index, orientation="h",
            marker=dict(color=CELESTE, cornerradius=4),
            text=[f"{a:.0f}%  ({ved})" for a, ved in zip(por_comp["Aprov"], por_comp["VED"])],
            textposition="outside", textfont=dict(color=MARINHO),
            customdata=por_comp["Jogos"],
            hovertemplate="%{y}: %{x:.0f}% em %{customdata} jogos<extra></extra>",
        ))
        fig.update_xaxes(range=[0, 118], showticklabels=False)
        fig.update_yaxes(gridcolor="rgba(0,0,0,0)")
        st.plotly_chart(estilo(fig), width="stretch")

    with st.container(key="card_mando"):
        st.subheader("Casa x Fora")
        mandos = []
        for m in ["Casa", "Fora"]:
            g = df[df["Mando"] == m]
            if len(g):
                mandos.append({"Mando": m, "Jogos": len(g), "Aproveitamento": f"{aproveitamento(g):.0f}%",
                               "V": (g.Resultado == "V").sum(), "E": (g.Resultado == "E").sum(),
                               "D": (g.Resultado == "D").sum(),
                               "Gols pró": g.Gols_Pro.sum(), "Gols contra": g.Gols_Contra.sum()})
        st.dataframe(pd.DataFrame(mandos), hide_index=True, width="stretch")

# ---------------------------------------------------------------------------
# Aba 2: estatísticas de jogo (só partidas com dados)
# ---------------------------------------------------------------------------
with aba_desempenho:
    com_stats = df.dropna(subset=["Posse"])
    st.caption(f"Baseado em **{len(com_stats)} de {len(df)} jogos** com estatísticas disponíveis na fonte.")

    if com_stats.empty:
        st.info("Nenhum jogo com estatísticas nesse recorte.")
    else:
        metricas = [
            ("Chutes", "Chutes", "Chutes_Contra"),
            ("Chutes no alvo", "Chutes_Alvo", "Chutes_Alvo_Contra"),
            ("Grandes chances", "Grandes_Chances", "Grandes_Chances_Contra"),
            ("Escanteios", "Escanteios", "Escanteios_Contra"),
        ]
        linhas = []
        for nome, pro, contra in metricas:
            par = com_stats[[pro, contra]].dropna()
            if len(par) >= MIN_JOGOS:  # média de 2 ou 3 jogos engana: só mostra com amostra mínima
                linhas.append((nome, par[pro].mean(), par[contra].mean(), len(par)))

        col_a, col_b = st.columns([3, 2])
        with col_a, st.container(key="card_medias"):
            st.subheader("Paysandu x adversários")
            st.caption(f"Média por jogo. Entre parênteses, quantos jogos têm o dado (mínimo {MIN_JOGOS}).")
            fig = go.Figure()
            nomes = [f"{l[0]} ({l[3]})" for l in linhas]
            for idx, (serie, cor) in enumerate([("Paysandu", CELESTE), ("Adversários", ADVERSARIO)], start=1):
                fig.add_bar(y=nomes, x=[l[idx] for l in linhas], name=serie, orientation="h",
                            marker=dict(color=cor, cornerradius=4),
                            text=[num_br(l[idx], 1) for l in linhas],
                            textposition="outside", textfont=dict(color=MARINHO),
                            hovertemplate=f"%{{y}} · {serie}: %{{x:.1f}}<extra></extra>")
            fig.update_layout(barmode="group", bargroupgap=0.08)
            fig.update_yaxes(autorange="reversed", gridcolor="rgba(0,0,0,0)")
            fig.update_xaxes(showticklabels=False, range=[0, max(max(l[1], l[2]) for l in linhas) * 1.2])
            st.plotly_chart(estilo(fig), width="stretch")

        with col_b, st.container(key="card_posse"):
            st.subheader("Posse de bola x resultado")
            st.caption("Ter mais a bola fez diferença?")
            fig = go.Figure()
            for r in "VED":
                parte = com_stats[com_stats["Resultado"] == r]
                fig.add_scatter(
                    x=parte["Posse"], y=[NOME_RESULTADO[r]] * len(parte), mode="markers",
                    name=NOME_RESULTADO[r], showlegend=False,
                    marker=dict(color=COR_RESULTADO[r], size=12, line=dict(color="#ffffff", width=2)),
                    customdata=parte[["Adversario", "Placar"]],
                    hovertemplate="%{customdata[0]} %{customdata[1]}<br>Posse: %{x:.0f}%<extra></extra>",
                )
            fig.add_vline(x=50, line=dict(color=EIXO, dash="dot", width=1))
            fig.update_xaxes(ticksuffix="%", showgrid=True, gridcolor=GRADE)
            fig.update_yaxes(categoryorder="array", categoryarray=["Derrota", "Empate", "Vitória"],
                             gridcolor="rgba(0,0,0,0)")
            st.plotly_chart(estilo(fig), width="stretch")

        with st.container(key="card_chutes"):
            st.subheader("Finalizações jogo a jogo")
            st.caption("Chutes a favor e contra em cada partida com dados.")
            fig = go.Figure()
            rotulo = com_stats["Data"].dt.strftime("%d/%m") + " " + com_stats["Adversario"]
            fig.add_scatter(x=rotulo, y=com_stats["Chutes"], name="Paysandu", mode="lines+markers",
                            line=dict(color=CELESTE, width=2), marker=dict(size=8),
                            customdata=com_stats["Placar"],
                            hovertemplate="Paysandu: %{y} chutes · placar %{customdata}<extra></extra>")
            fig.add_scatter(x=rotulo, y=com_stats["Chutes_Contra"], name="Adversário", mode="lines+markers",
                            line=dict(color=ADVERSARIO, width=2), marker=dict(size=8),
                            hovertemplate="Adversário: %{y} chutes<extra></extra>")
            fig.update_layout(hovermode="x unified")
            fig.update_xaxes(tickangle=-45)
            st.plotly_chart(estilo(fig, 380), width="stretch")

# ---------------------------------------------------------------------------
# Aba 3: tabela de jogos (com escudo do adversário)
# ---------------------------------------------------------------------------
with aba_jogos, st.container(key="card_tabela"):
    icone = {"V": "🟢 V", "E": "⚪ E", "D": "🔴 D"}
    def texto(serie, sufixo=""):  # célula vazia vira "—" em vez de "None"
        return serie.map(lambda x: "—" if pd.isna(x) else f"{x:.0f}{sufixo}")

    tabela = (df.assign(Res=df["Resultado"].map(icone), Posse=texto(df["Posse"], "%"),
                        Chutes=texto(df["Chutes"]), Chutes_Alvo=texto(df["Chutes_Alvo"]),
                        Escanteios=texto(df["Escanteios"]))
                [["Data", "Escudo_Adversario", "Adversario", "Placar", "Res", "Competicao", "Fase",
                  "Mando", "Posse", "Chutes", "Chutes_Alvo", "Escanteios"]]
                .sort_values("Data", ascending=False))
    st.dataframe(
        tabela, hide_index=True, width="stretch", height=600, row_height=40,
        column_config={
            "Data": st.column_config.DateColumn(format="DD/MM/YYYY"),
            "Escudo_Adversario": st.column_config.ImageColumn("", width="small"),
            "Adversario": "Adversário",
            "Res": "Resultado",
            "Competicao": "Competição",
            "Chutes_Alvo": "No alvo",
        },
    )
    st.download_button("Baixar CSV", tabela.drop(columns="Escudo_Adversario").to_csv(index=False).encode("utf-8-sig"),
                       file_name=f"paysandu_{temporada}.csv", mime="text/csv")

# ---------------------------------------------------------------------------
# Rodapé com autoria
# ---------------------------------------------------------------------------
st.markdown(f"""
<div class="rodape">
  Desenvolvido por <strong>{AUTOR}</strong> · <a href="{REPOSITORIO}" target="_blank">código no GitHub</a><br>
  Dados: ESPN e OGol · Projeto de estudo, sem fins comerciais
</div>
""", unsafe_allow_html=True)
