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

# --- COLUNAS PRINCIPAIS ---
colunas_grupo = ["Escritório", "Unidade", "Carteira"]
colunas_indicadores = [
    "Oper. Contrat.",
    "Contrat. Mulher",
    "Contrat. Melhorias Sanitárias",
    "Contrat. Quintais Produtivos",
]

# --- FILTROS ---
st.sidebar.header("🔎 Filtros")
escritorio = st.sidebar.multiselect("Escolha o Escritório:", sorted(df["Escritório"].dropna().unique()))
unidade = st.sidebar.multiselect("Escolha a Unidade:", sorted(df["Unidade"].dropna().unique()))
carteira = st.sidebar.multiselect("Escolha a Carteira:", sorted(df["Carteira"].dropna().unique()))

# --- APLICA OS FILTROS ---
df_filtrado = df.copy()
if escritorio:
    df_filtrado = df_filtrado[df_filtrado["Escritório"].isin(escritorio)]
if unidade:
    df_filtrado = df_filtrado[df_filtrado["Unidade"].isin(unidade)]
if carteira:
    df_filtrado = df_filtrado[df_filtrado["Carteira"].isin(carteira)]

# --- AGRUPAMENTO ---
df_agrupado = (
    df_filtrado.groupby(colunas_grupo, dropna=False)[colunas_indicadores]
    .sum()
    .reset_index()
)

# --- KPIs ---
st.title("📈 Dashboard de Carteiras Agro")

total_operacoes = df_agrupado["Oper. Contrat."].sum()
total_mulheres = df_agrupado["Contrat. Mulher"].sum()
total_melhorias = df_agrupado["Contrat. Melhorias Sanitárias"].sum()
total_quintais = df_agrupado["Contrat. Quintais Produtivos"].sum()

col1, col2, col3, col4 = st.columns(4)
col1.metric("💼 Operações Contratadas", f"{total_operacoes:,.0f}")
col2.metric("👩 Contratações Mulher", f"{total_mulheres:,.0f}")
col3.metric("🚰 Melhorias Sanitárias", f"{total_melhorias:,.0f}")
col4.metric("🌱 Quintais Produtivos", f"{total_quintais:,.0f}")

st.markdown("---")

# --- GRÁFICO 1: Operações por Escritório ---
graf1 = px.bar(
    df_agrupado.groupby("Escritório", as_index=False)["Oper. Contrat."].sum(),
    x="Escritório",
    y="Oper. Contrat.",
    title="📊 Operações Contratadas por Escritório",
    text_auto=True,
)
st.plotly_chart(graf1, use_container_width=True)

# --- GRÁFICO 2: Comparativo entre indicadores ---
df_melt = df_agrupado.melt(
    id_vars=["Escritório"], 
    value_vars=colunas_indicadores, 
    var_name="Indicador", 
    value_name="Valor"
)
graf2 = px.bar(
    df_melt,
    x="Escritório",
    y="Valor",
    color="Indicador",
    barmode="group",
    title="📊 Comparativo de Indicadores por Escritório"
)
st.plotly_chart(graf2, use_container_width=True)

# --- TABELA DETALHADA ---
st.markdown("### 🧾 Detalhamento por Carteira")
st.dataframe(df_agrupado)

# --- DOWNLOAD DO RESULTADO ---
csv = df_agrupado.to_csv(index=False).encode("utf-8-sig")
st.download_button("📥 Baixar Dados Agrupados (CSV)", csv, "dados_agrupados.csv", "text/csv")
