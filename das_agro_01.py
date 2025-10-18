import streamlit as st
import pandas as pd
import plotly.express as px
import os

# --- CONFIGURAÇÃO INICIAL ---
st.set_page_config(page_title="📊 Dashboard Agro", layout="wide")

# --- LEITURA DO ARQUIVO ---
caminho_arquivo = r"C:\dash_agro\dados_pbi\carteiras\contratação_carteiras.xlsx"

if not os.path.exists(caminho_arquivo):
    st.error("❌ Arquivo Excel não encontrado. Verifique o caminho especificado.")
    st.stop()

df = pd.read_excel(caminho_arquivo)
df.columns = df.columns.str.strip()

# --- COLUNAS ---
colunas_grupo = ["Escritório", "Unidade", "Agente"]
colunas_indicadores = [
    "Oper. Contrat.",
    "Contrat. Mulher",
    "Contrat.  Jovem",
    "Contrat. Melhorias Sanitárias",
    "Contrat. Quintais Produtivos",
]

# --- LIMPEZA ---
df = df.dropna(subset=["Escritório", "Unidade", "Agente"], how="any")

# --- ABA PRINCIPAL ---
st.title("🌾 Dashboard de Contratações - Agro")

tabs = st.tabs(["🏢 Escritório", "🗂️ Unidade", "👨‍🌾 Agente"])

# ==========================================================
# 1️⃣ ABA - ESCRITÓRIO
# ==========================================================
with tabs[0]:
    st.header("🏢 Visão por Escritório")

    # Agrupamento
    df_escritorio = df.groupby("Escritório")[colunas_indicadores].sum().reset_index()

    # KPIs
    total_oper = df_escritorio["Oper. Contrat."].sum()
    total_mulher = df_escritorio["Contrat. Mulher"].sum()
    total_jovem = df_escritorio["Contrat.  Jovem"].sum()
    total_melh = df_escritorio["Contrat. Melhorias Sanitárias"].sum()
    total_quintal = df_escritorio["Contrat. Quintais Produtivos"].sum()

    # Percentuais
    pct_mulher = (total_mulher / total_oper * 100) if total_oper > 0 else 0
    pct_jovem = (total_jovem / total_oper * 100) if total_oper > 0 else 0
    pct_melh = (total_melh / total_oper * 100) if total_oper > 0 else 0
    pct_quintal = (total_quintal / total_oper * 100) if total_oper > 0 else 0

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("💼 Operações Contratadas", f"{total_oper:,.0f}")
    c2.metric("👩 Mulher", f"{total_mulher:,.0f}", f"{pct_mulher:.1f}%")
    c3.metric("🧑 Jovem", f"{total_jovem:,.0f}", f"{pct_jovem:.1f}%")
    c4.metric("🚰 Melh. Sanitárias", f"{total_melh:,.0f}", f"{pct_melh:.1f}%")
    c5.metric("🌱 Quintais Prod.", f"{total_quintal:,.0f}", f"{pct_quintal:.1f}%")

    st.markdown("---")

    # Gráfico comparativo
    df_melt = df_escritorio.melt(
        id_vars=["Escritório"], 
        value_vars=colunas_indicadores, 
        var_name="Indicador", 
        value_name="Valor"
    )

    graf1 = px.bar(
        df_melt,
        x="Escritório",
        y="Valor",
        color="Indicador",
        barmode="group",
        title="📊 Indicadores por Escritório"
    )
    st.plotly_chart(graf1, use_container_width=True)

    # Tabela
    st.dataframe(df_escritorio, use_container_width=True)

# ==========================================================
# 2️⃣ ABA - UNIDADE
# ==========================================================
with tabs[1]:
    st.header("🗂️ Visão por Unidade")

    # Filtro dinâmico baseado na aba anterior
    escritorio_sel = st.multiselect(
        "Selecione o Escritório:", sorted(df["Escritório"].unique())
    )
    df_unidade = df.copy()
    if escritorio_sel:
        df_unidade = df_unidade[df_unidade["Escritório"].isin(escritorio_sel)]

    df_unidade = df_unidade.groupby(["Escritório", "Unidade"])[colunas_indicadores].sum().reset_index()

    graf2 = px.bar(
        df_unidade.melt(id_vars=["Unidade"], value_vars=colunas_indicadores, var_name="Indicador", value_name="Valor"),
        x="Unidade",
        y="Valor",
        color="Indicador",
        barmode="group",
        title="📈 Indicadores por Unidade"
    )
    st.plotly_chart(graf2, use_container_width=True)

    st.dataframe(df_unidade, use_container_width=True)

# ==========================================================
# 3️⃣ ABA - AGENTE
# ==========================================================
with tabs[2]:
    st.header("👨‍🌾 Visão por Agente")

    # Filtro de Escritório
    escritorio_sel = st.multiselect(
        "Filtrar Escritório:",
        sorted(df["Escritório"].unique())
    )

    # Filtro dinâmico de Unidade (depende do Escritório)
    if escritorio_sel:
        unidades_disponiveis = sorted(df[df["Escritório"].isin(escritorio_sel)]["Unidade"].unique())
    else:
        unidades_disponiveis = sorted(df["Unidade"].unique())

    unidade_sel = st.multiselect(
        "Filtrar Unidade:",
        unidades_disponiveis
    )

    # Filtro dinâmico de Agente (depende de Unidade e Escritório)
    df_agente = df.copy()
    if escritorio_sel:
        df_agente = df_agente[df_agente["Escritório"].isin(escritorio_sel)]
    if unidade_sel:
        df_agente = df_agente[df_agente["Unidade"].isin(unidade_sel)]

    agentes_disponiveis = sorted(df_agente["Agente"].unique())
    agente_sel = st.multiselect(
        "Filtrar Agente:",
        agentes_disponiveis
    )

    if agente_sel:
        df_agente = df_agente[df_agente["Agente"].isin(agente_sel)]

    # Agrupamento
    df_agente = (
        df_agente.groupby(["Escritório", "Unidade", "Agente"])[colunas_indicadores]
        .sum()
        .reset_index()
    )

    # Gráfico
    df_melt = df_agente.melt(
        id_vars=["Agente"],
        value_vars=colunas_indicadores,
        var_name="Indicador",
        value_name="Valor"
    )

    graf3 = px.bar(
        df_melt,
        x="Agente",
        y="Valor",
        color="Indicador",
        title="🌾 Indicadores por Agente"
    )
    st.plotly_chart(graf3, use_container_width=True)

    # Tabela
    st.dataframe(df_agente, use_container_width=True)
