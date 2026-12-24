"""Data Pilot — Painel de Vendas e Chat com Agente de IA (Streamlit + Plotly + OpenRouter).

Execute sempre com:
    streamlit run app.py
"""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from src import metrics
from src.agent import ask_data_pilot, get_model_name, is_configured
from src.data_prep import load_clean_data
from src.tools import TOOLS_SCHEMA

st.set_page_config(
    page_title="Data Pilot — Painel de Vendas",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)


def fmt_brl(valor: float) -> str:
    """Formata numero float no padrao monetario brasileiro (R$ 1.234,56)."""
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def fmt_pct(valor: float) -> str:
    return f"{valor:.2f}%".replace(".", ",")


@st.cache_data
def get_dataset() -> pd.DataFrame:
    return load_clean_data()


df = get_dataset()
categorias = ["Todas"] + metrics.listar_categorias(df)

# --- Sidebar: navegacao entre os dois menus ---
st.sidebar.title("🧭 Data Pilot")
st.sidebar.caption("O Python calcula, a IA só explica.")
menu = st.sidebar.radio(
    "Navegação",
    options=["📊 Painel de Vendas", "💬 Conversa com os Dados"],
    index=0,
)
st.sidebar.divider()
st.sidebar.markdown(
    f"**Base limpa:** `{len(df):,}` pedidos válidos  \n"
    f"**Período:** `{df['data'].min().strftime('%d/%m/%Y')}` a `{df['data'].max().strftime('%d/%m/%Y')}`  \n"
    f"**Modelo:** `{get_model_name()}`"
)

# ==============================================================================
# MENU 1: PAINEL DE VENDAS
# ==============================================================================
if menu == "📊 Painel de Vendas":
    st.title("📊 Painel de Vendas — Data Pilot")
    st.caption(
        "Métricas calculadas exclusivamente sobre pedidos **concluídos** "
        "(exceto a taxa de cancelamento, que considera todos os pedidos do filtro)."
    )

    col_f1, col_f2, col_f3 = st.columns([2, 1.5, 1.5])
    with col_f1:
        categoria_sel = st.selectbox("Filtrar por categoria", options=categorias, index=0)
    with col_f2:
        data_ini_sel = st.date_input(
            "Data inicial",
            value=df["data"].min().date(),
            min_value=df["data"].min().date(),
            max_value=df["data"].max().date(),
        )
    with col_f3:
        data_fim_sel = st.date_input(
            "Data final",
            value=df["data"].max().date(),
            min_value=df["data"].min().date(),
            max_value=df["data"].max().date(),
        )

    if data_ini_sel > data_fim_sel:
        st.error("A data inicial não pode ser maior que a data final.")
        st.stop()

    cat_arg = None if categoria_sel == "Todas" else categoria_sel
    dt_ini_arg = data_ini_sel.strftime("%Y-%m-%d")
    dt_fim_arg = data_fim_sel.strftime("%Y-%m-%d")

    # Calculos via src/metrics.py (mesmas funcoes usadas pelas ferramentas do chat!)
    m_receita = metrics.receita_total(df, cat_arg, dt_ini_arg, dt_fim_arg)
    m_pedidos = metrics.total_pedidos(df, cat_arg, dt_ini_arg, dt_fim_arg)
    m_ticket = metrics.ticket_medio(df, cat_arg, dt_ini_arg, dt_fim_arg)
    m_clientes = metrics.clientes_unicos(df, cat_arg, dt_ini_arg, dt_fim_arg)
    m_rec_cliente = metrics.receita_media_por_cliente(df, cat_arg, dt_ini_arg, dt_fim_arg)
    m_cancel = metrics.taxa_cancelamento(df, cat_arg, dt_ini_arg, dt_fim_arg)

    st.divider()

    # Cards de KPIs
    c1, c2, c3 = st.columns(3)
    c1.metric("Receita Total", fmt_brl(m_receita["valor"]))
    c2.metric("Pedidos Concluídos", f"{m_pedidos['valor']:,}".replace(",", "."))
    c3.metric("Ticket Médio", fmt_brl(m_ticket["valor"]))

    c4, c5, c6 = st.columns(3)
    c4.metric("Clientes Únicos", f"{m_clientes['valor']:,}".replace(",", "."))
    c5.metric("Receita Média / Cliente", fmt_brl(m_rec_cliente["valor"]))
    c6.metric(
        "Taxa de Cancelamento",
        fmt_pct(m_cancel["valor"]),
        help=f"{m_cancel['pedidos_cancelados']} cancelados de {m_cancel['total_pedidos_todos_status']} pedidos.",
    )

    st.divider()

    # Grafico principal: Receita por mes (Plotly)
    dados_mes = metrics.receita_por_mes(df, cat_arg, dt_ini_arg, dt_fim_arg)["meses"]
    if dados_mes:
        df_mes = pd.DataFrame(dados_mes)
        fig_mes = px.bar(
            df_mes,
            x="mes",
            y="receita",
            text=df_mes["receita"].apply(fmt_brl),
            title=f"Receita Mensal — Categoria: {categoria_sel}",
            labels={"mes": "Mês", "receita": "Receita (R$)"},
            color_discrete_sequence=["#2a9d8f"],
        )
        fig_mes.update_traces(textposition="outside", hovertemplate="<b>%{x}</b><br>Receita: R$ %{y:,.2f}<extra></extra>")
        fig_mes.update_layout(height=420, xaxis_tickangle=-30, margin=dict(t=60, b=60))
        st.plotly_chart(fig_mes, width="stretch")
    else:
        st.info("Nenhuma venda concluída encontrada para o filtro selecionado.")

    # Graficos secundarios: Top 5 Cidades (melhoria!) e Receita por Categoria
    col_g1, col_g2 = st.columns(2)

    with col_g1:
        dados_cidades = metrics.top_cidades(df, n=5, categoria=cat_arg, data_inicio=dt_ini_arg, data_fim=dt_fim_arg)["cidades"]
        if dados_cidades:
            df_cid = pd.DataFrame(dados_cidades).sort_values("receita", ascending=True)
            fig_cid = px.bar(
                df_cid,
                x="receita",
                y="cidade",
                orientation="h",
                text=df_cid["receita"].apply(fmt_brl),
                title="Top 5 Cidades que Mais Vendem",
                labels={"receita": "Receita (R$)", "cidade": "Cidade"},
                color_discrete_sequence=["#e76f51"],
            )
            fig_cid.update_traces(textposition="outside")
            fig_cid.update_layout(height=380, margin=dict(t=60, r=90))
            st.plotly_chart(fig_cid, width="stretch")

    with col_g2:
        dados_cat = metrics.resumo_por_categoria(df, dt_ini_arg, dt_fim_arg)["categorias"]
        if dados_cat:
            df_cat = pd.DataFrame(dados_cat).sort_values("receita", ascending=True)
            fig_cat = px.bar(
                df_cat,
                x="receita",
                y="categoria",
                orientation="h",
                text=df_cat["receita"].apply(fmt_brl),
                title="Receita por Categoria (Período Selecionado)",
                labels={"receita": "Receita (R$)", "categoria": "Categoria"},
                color_discrete_sequence=["#457b9d"],
            )
            fig_cat.update_traces(textposition="outside")
            fig_cat.update_layout(height=380, margin=dict(t=60, r=90))
            st.plotly_chart(fig_cat, width="stretch")

    with st.expander("📄 Ver amostra da base limpa (sales_clean.csv)"):
        st.dataframe(df.head(20), width="stretch")


# ==============================================================================
# MENU 2: CONVERSA COM OS DADOS (CHAT IA)
# ==============================================================================
else:
    st.title("💬 Conversa com os Dados")
    st.caption(
        "Faça perguntas em português. O modelo do OpenRouter escolhe qual ferramenta Python "
        "executar e explica **apenas** os números calculados pelo código."
    )

    if not is_configured():
        st.warning(
            "⚠️ **Chave da API não configurada.** Copie `.env.example` para `.env`, "
            "adicione sua `OPENROUTER_API_KEY` gratuita (https://openrouter.ai/keys) "
            "e reinicie o Streamlit."
        )

    with st.expander(f"🛠️ Ver ferramentas disponíveis ao agente ({len(TOOLS_SCHEMA)})"):
        for tool in TOOLS_SCHEMA:
            fn = tool["function"]
            params = ", ".join(fn["parameters"]["properties"].keys()) or "nenhum"
            st.markdown(f"- **`{fn['name']}({params})`**: {fn['description']}")

    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []

    st.markdown("**Sugestões rápidas:**")
    sugestoes = [
        "Qual foi a receita total e o ticket médio da loja?",
        "Quais são as 5 cidades que mais vendem?",
        "Qual a receita média por cliente em Eletronicos?",
        "Qual foi a receita total entre 2025-01-01 e 2025-03-31?",
        "Qual é a taxa de cancelamento geral?",
    ]
    cols_sug = st.columns(len(sugestoes))
    pergunta_clicada = None
    for col, sug in zip(cols_sug, sugestoes):
        if col.button(sug, width="stretch"):
            pergunta_clicada = sug

    # Exibe historico da conversa
    for msg in st.session_state.chat_history:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg.get("ferramentas"):
                with st.expander(f"🔍 Ferramentas executadas ({len(msg['ferramentas'])})"):
                    for f in msg["ferramentas"]:
                        st.markdown(f"**`{f['ferramenta']}`** — argumentos: `{f['argumentos']}`")
                        st.json(f["resultado"])

    pergunta_input = st.chat_input("Pergunte sobre receita, pedidos, clientes, meses, cidades ou categorias...")
    pergunta = pergunta_clicada or pergunta_input

    if pergunta:
        st.session_state.chat_history.append({"role": "user", "content": pergunta})
        with st.chat_message("user"):
            st.markdown(pergunta)

        with st.chat_message("assistant"):
            with st.spinner("Consultando o modelo e executando as ferramentas Python..."):
                try:
                    resposta, ferramentas = ask_data_pilot(
                        pergunta,
                        df,
                        history=st.session_state.chat_history[:-1],
                    )
                    st.markdown(resposta)
                    if ferramentas:
                        with st.expander(f"🔍 Ferramentas executadas ({len(ferramentas)})"):
                            for f in ferramentas:
                                st.markdown(f"**`{f['ferramenta']}`** — argumentos: `{f['argumentos']}`")
                                st.json(f["resultado"])

                    st.session_state.chat_history.append({
                        "role": "assistant",
                        "content": resposta,
                        "ferramentas": ferramentas,
                    })
                except Exception as exc:
                    erro_msg = f"❌ Não foi possível concluir a resposta: {exc}"
                    st.error(erro_msg)
                    st.session_state.chat_history.append({
                        "role": "assistant",
                        "content": erro_msg,
                    })
