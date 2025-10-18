import streamlit as st
import pandas as pd
import plotly.express as px
import os

# --- CONFIGURAÇÕES ---
st.set_page_config(page_title="📊 Dashboard Agro - Contratação de Carteiras", layout="wide")

# --- LEITURA DO ARQUIVO ---
caminho_arquivo = r"C:\dash_agro\dados_pbi\carteiras\contratação_carteiras.xlsx"

if not os.path.exists(caminho_arquivo):
    st.error("❌ Arquivo Excel não encontrado. Verifique o caminho especificado.")
    st.stop()

df = pd.read_excel(caminho_arquivo)
df.columns = df.columns.str.strip()

# --- COLUNAS PRINCIPAIS ---
col_escritorio = "Escritório"
col_unidade = "Unidade"
col_agente = "Agente"

colunas_indicadores = [
    "Oper. Contrat.",
    "Contrat. Mulher",
    "Contrat. Melhorias Sanitárias",
    "Contrat. Quintais Produtivos",
    "Contrat.  Jovem",
]

# --- FILTROS INTERLIGADOS ---
st.sidebar.header("🔎 Filtros")

# Filtro 1: Escritório
escritorios = sorted(df[col_escritorio].dropna().unique())
escritorio_sel = st.sidebar.selectbox("Escolha o Escritório:", ["Todos"] + list(escritorios))

df_filtrado = df.copy()
if escritorio_sel != "Todos":
    df_filtrado = df_filtrado[df_filtrado[col_escritorio] == escritorio_sel]

# Filtro 2: Unidade (dependente do Escritório)
unidades = sorted(df_filtrado[col_unidade].dropna().unique())
unidade_sel = st.sidebar.selectbox("Escolha a Unidade:", ["Todas"] + list(unidades))

if unidade_sel != "Todas":
    df_filtrado = df_filtrado[df_filtrado[col_unidade] == unidade_sel]

# Filtro 3: Agente (dependente da Unidade)
agentes = sorted(df_filtrado[col_agente].dropna().unique())
agente_sel = st.sidebar.selectbox("Escolha o Agente:", ["Todos"] + list(agentes))

if agente_sel != "Todos":
    df_filtrado = df_filtrado[df_filtrado[col_agente] == agente_sel]

# --- AGRUPAMENTO ---
colunas_grupo = [col_escritorio, col_unidade, col_agente]
df_agrupado = (
    df_filtrado.groupby(colunas_grupo, dropna=False)[colunas_indicadores]
    .sum()
    .reset_index()
)

# --- CÁLCULO DE PERCENTUAIS ---
totais = df_agrupado[colunas_indicadores].sum()
for col in colunas_indicadores:
    perc_col = col + " %"
    df_agrupado[perc_col] = (df_agrupado[col] / totais[col] * 100).round(2)

# --- KPIs GERAIS ---
st.title("📈 Dashboard de Contratação por Agente")

col1, col2, col3, col4, col5 = st.columns(5)
col1.metric("💼 Operações Contratadas", f"{totais['Oper. Contrat.']:,.0f}")
col2.metric("👩 Contratações Mulher", f"{totais['Contrat. Mulher']:,.0f}")
col3.metric("🚰 Melhorias Sanitárias", f"{totais['Contrat. Melhorias Sanitárias']:,.0f}")
col4.metric("🌱 Quintais Produtivos", f"{totais['Contrat. Quintais Produtivos']:,.0f}")
col5.metric("🧒 Jovem", f"{totais['Contrat.  Jovem']:,.0f}")

st.markdown("---")

# --- GRÁFICO 1: Operações por Escritório ---
graf1 = px.bar(
    df_agrupado.groupby(col_escritorio, as_index=False)["Oper. Contrat."].sum(),
    x=col_escritorio,
    y="Oper. Contrat.",
    title="📊 Operações Contratadas por Escritório",
    text_auto=True,
)
st.plotly_chart(graf1, use_container_width=True)

# --- GRÁFICO 2: Comparativo entre indicadores ---
df_melt = df_agrupado.melt(
    id_vars=[col_escritorio],
    value_vars=colunas_indicadores,
    var_name="Indicador",
    value_name="Valor"
)
graf2 = px.bar(
    df_melt,
    x=col_escritorio,
    y="Valor",
    color="Indicador",
    barmode="group",
    title="📊 Comparativo de Indicadores por Escritório"
)
st.plotly_chart(graf2, use_container_width=True)

# --- TABELA DETALHADA ---
st.markdown("### 🧾 Detalhamento por Agente")
st.dataframe(df_agrupado)

# --- DOWNLOAD DO RESULTADO ---
csv = df_agrupado.to_csv(index=False).encode("utf-8-sig")
st.download_button("📥 Baixar Dados Agrupados (CSV)", csv, "dados_agrupados.csv", "text/csv")
