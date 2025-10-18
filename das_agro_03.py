import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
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

# Colunas originais e abreviações para títulos
colunas_indicadores = [
    "Oper. Contrat.",
    "Valor Contratado", 
    "Contrat. Custeio",
    "Contrat.  Jovem",
    "Contrat. Melhorias Sanitárias",
    "Contrat. Quintais Produtivos"
]

# Abreviações para os gráficos
abreviacoes = {
    "Oper. Contrat.": "Operações",
    "Valor Contratado": "Valor",
    "Contrat. Custeio": "Custeio", 
    "Contrat.  Jovem": "Jovem",
    "Contrat. Melhorias Sanitárias": "Melh. Sanit.",
    "Contrat. Quintais Produtivos": "Quintais"
}

# --- FUNÇÃO PARA FORMATAR VALORES ---
def formatar_valor(valor, tipo='numero'):
    """Formata valores como números ou monetários"""
    if tipo == 'moeda':
        if valor >= 1_000_000:
            return f"R$ {valor/1_000_000:.1f}M"
        elif valor >= 1_000:
            return f"R$ {valor/1_000:.1f}K"
        else:
            return f"R$ {valor:,.0f}"
    else:
        if valor >= 1_000_000:
            return f"{valor/1_000_000:.1f}M"
        elif valor >= 1_000:
            return f"{valor/1_000:.1f}K"
        else:
            return f"{valor:,.0f}"

# --- LIMPEZA ---
df = df.dropna(subset=["Escritório", "Unidade", "Agente"], how="any")

# --- ABA PRINCIPAL ---
st.title("🌾 Dashboard de Contratações - Agro")

tabs = st.tabs(["🏢 Escritório", "🗂️ Unidade", "👨‍🌾 Agente", "📈 Comparação"])

# ==========================================================
# 1️⃣ ABA - ESCRITÓRIO
# ==========================================================
with tabs[0]:
    st.header("🏢 Visão por Escritório")

    df_escritorio = df.groupby("Escritório")[colunas_indicadores].sum().reset_index()

    total_oper = df_escritorio["Oper. Contrat."].sum()
    total_valor = df_escritorio["Valor Contratado"].sum()
    total_custeio = df_escritorio["Contrat. Custeio"].sum()
    total_jovem = df_escritorio["Contrat.  Jovem"].sum()
    total_melh = df_escritorio["Contrat. Melhorias Sanitárias"].sum()
    total_quintal = df_escritorio["Contrat. Quintais Produtivos"].sum()

    # Percentuais
    pct_jovem = (total_jovem / total_oper * 100) if total_oper > 0 else 0
    pct_melh = (total_melh / total_oper * 100) if total_oper > 0 else 0
    pct_quintal = (total_quintal / total_oper * 100) if total_oper > 0 else 0
    pct_custeio = (total_custeio / total_oper * 100) if total_oper > 0 else 0

    c1, c2, c3, c4, c5, c6 = st.columns(6)
    c1.metric("💼 Operações", formatar_valor(total_oper))
    c2.metric("💰 Valor", formatar_valor(total_valor, 'moeda'))
    c3.metric("🏦 Custeio", formatar_valor(total_custeio), f"{pct_custeio:.1f}%")
    c4.metric("🧑 Jovem", formatar_valor(total_jovem), f"{pct_jovem:.1f}%")
    c5.metric("🚰 Melh. Sanit.", formatar_valor(total_melh), f"{pct_melh:.1f}%")
    c6.metric("🌱 Quintais", formatar_valor(total_quintal), f"{pct_quintal:.1f}%")

    st.markdown("---")

    df_melt = df_escritorio.melt(
        id_vars=["Escritório"],
        value_vars=colunas_indicadores,
        var_name="Indicador",
        value_name="Valor"
    )
    
    # Aplicar abreviações nos nomes dos indicadores
    df_melt['Indicador_abrev'] = df_melt['Indicador'].map(abreviacoes)

    graf1 = px.bar(
        df_melt,
        x="Escritório",
        y="Valor",
        color="Indicador_abrev",
        barmode="group",
        title="📊 Indicadores por Escritório",
        labels={"Indicador_abrev": "Indicador", "Valor": "Quantidade"}
    )
    st.plotly_chart(graf1, use_container_width=True)

    # Formatar DataFrame para exibição
    df_display = df_escritorio.copy()
    for col in colunas_indicadores:
        if col == "Valor Contratado":
            df_display[col] = df_display[col].apply(lambda x: formatar_valor(x, 'moeda'))
        else:
            df_display[col] = df_display[col].apply(formatar_valor)
    
    st.dataframe(df_display, use_container_width=True)

# ==========================================================
# 2️⃣ ABA - UNIDADE
# ==========================================================
with tabs[1]:
    st.header("🗂️ Visão por Unidade")

    escritorio_sel = st.multiselect(
        "Selecione o Escritório:", sorted(df["Escritório"].unique())
    )
    df_unidade = df.copy()
    if escritorio_sel:
        df_unidade = df_unidade[df_unidade["Escritório"].isin(escritorio_sel)]

    df_unidade = df_unidade.groupby(["Escritório", "Unidade"])[colunas_indicadores].sum().reset_index()

    df_melt_unidade = df_unidade.melt(
        id_vars=["Unidade"], 
        value_vars=colunas_indicadores, 
        var_name="Indicador", 
        value_name="Valor"
    )
    
    # Aplicar abreviações
    df_melt_unidade['Indicador_abrev'] = df_melt_unidade['Indicador'].map(abreviacoes)

    graf2 = px.bar(
        df_melt_unidade,
        x="Unidade",
        y="Valor",
        color="Indicador_abrev",
        barmode="group",
        title="📈 Indicadores por Unidade",
        labels={"Indicador_abrev": "Indicador", "Valor": "Quantidade"}
    )
    st.plotly_chart(graf2, use_container_width=True)

    # Formatar DataFrame para exibição
    df_unidade_display = df_unidade.copy()
    for col in colunas_indicadores:
        if col == "Valor Contratado":
            df_unidade_display[col] = df_unidade_display[col].apply(lambda x: formatar_valor(x, 'moeda'))
        else:
            df_unidade_display[col] = df_unidade_display[col].apply(formatar_valor)
    
    st.dataframe(df_unidade_display, use_container_width=True)

# ==========================================================
# 3️⃣ ABA - AGENTE
# ==========================================================
with tabs[2]:
    st.header("👨‍🌾 Visão por Agente")

    # Filtro de Escritório
    escritorio_sel = st.multiselect(
        "Filtrar Escritório:",
        sorted(df["Escritório"].unique()),
        key="agente_escritorio"
    )

    # Filtro dinâmico de Unidade (depende do Escritório)
    if escritorio_sel:
        unidades_disponiveis = sorted(df[df["Escritório"].isin(escritorio_sel)]["Unidade"].unique())
    else:
        unidades_disponiveis = sorted(df["Unidade"].unique())

    unidade_sel = st.multiselect(
        "Filtrar Unidade:",
        unidades_disponiveis,
        key="agente_unidade"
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
        agentes_disponiveis,
        key="agente_agente"
    )

    if agente_sel:
        df_agente = df_agente[df_agente["Agente"].isin(agente_sel)]

    df_agente = (
        df_agente.groupby(["Escritório", "Unidade", "Agente"])[colunas_indicadores]
        .sum()
        .reset_index()
    )

    df_melt = df_agente.melt(
        id_vars=["Agente"],
        value_vars=colunas_indicadores,
        var_name="Indicador",
        value_name="Valor"
    )
    
    # Aplicar abreviações
    df_melt['Indicador_abrev'] = df_melt['Indicador'].map(abreviacoes)

    graf3 = px.bar(
        df_melt,
        x="Agente",
        y="Valor",
        color="Indicador_abrev",
        title="🌾 Indicadores por Agente",
        labels={"Indicador_abrev": "Indicador", "Valor": "Quantidade"}
    )
    st.plotly_chart(graf3, use_container_width=True)

    # Formatar DataFrame para exibição
    df_agente_display = df_agente.copy()
    for col in colunas_indicadores:
        if col == "Valor Contratado":
            df_agente_display[col] = df_agente_display[col].apply(lambda x: formatar_valor(x, 'moeda'))
        else:
            df_agente_display[col] = df_agente_display[col].apply(formatar_valor)
    
    st.dataframe(df_agente_display, use_container_width=True)

# ==========================================================
# 4️⃣ ABA - COMPARAÇÃO (RADAR CHART)
# ==========================================================
with tabs[3]:
    st.header("📈 Comparação entre Escritórios")
    
    # Preparar dados para radar chart
    df_radar = df.groupby("Escritório")[colunas_indicadores].sum().reset_index()
    
    # Normalizar os dados para o radar chart (0-1)
    df_normalizado = df_radar.copy()
    for coluna in colunas_indicadores:
        if coluna != "Escritório":
            max_val = df_normalizado[coluna].max()
            if max_val > 0:
                df_normalizado[coluna] = df_normalizado[coluna] / max_val
    
    # Seleção de escritórios para comparação
    st.subheader("Seleção de Escritórios para Comparação")
    
    todos_escritorios = sorted(df_radar["Escritório"].unique())
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        escritorio1 = st.selectbox(
            "Primeiro Escritório:",
            todos_escritorios,
            index=0 if len(todos_escritorios) > 0 else None
        )
    
    with col2:
        escritorio2 = st.selectbox(
            "Segundo Escritório:",
            [""] + [e for e in todos_escritorios if e != escritorio1],
            index=0
        )
    
    with col3:
        escritorio3 = st.selectbox(
            "Terceiro Escritório (opcional):",
            [""] + [e for e in todos_escritorios if e != escritorio1 and e != escritorio2],
            index=0
        )
    
    # Lista de escritórios selecionados
    escritorios_selecionados = [escritorio1]
    if escritorio2:
        escritorios_selecionados.append(escritorio2)
    if escritorio3:
        escritorios_selecionados.append(escritorio3)
    
    if len(escritorios_selecionados) >= 1:
        st.subheader("📊 Radar Chart - Comparação Normalizada")
        
        # Criar radar chart
        fig_radar = go.Figure()
        
        # Cores para as linhas
        cores = ['#1f77b4', '#ff7f0e', '#2ca02c']
        
        for i, escritorio in enumerate(escritorios_selecionados):
            dados_escritorio = df_normalizado[df_normalizado["Escritório"] == escritorio]
            
            if not dados_escritorio.empty:
                valores = dados_escritorio[colunas_indicadores].iloc[0].tolist()
                # Fechar o radar (repetir o primeiro valor no final)
                valores.append(valores[0])
                
                # Nomes dos eixos com abreviações
                categorias = [abreviacoes[col] for col in colunas_indicadores]
                categorias.append(categorias[0])  # Fechar o radar
                
                fig_radar.add_trace(go.Scatterpolar(
                    r=valores,
                    theta=categorias,
                    fill='toself' if len(escritorios_selecionados) == 1 else 'none',
                    name=escritorio,
                    line=dict(color=cores[i % len(cores)], width=3),
                    opacity=0.8
                ))
        
        fig_radar.update_layout(
            polar=dict(
                radialaxis=dict(
                    visible=True,
                    range=[0, 1],
                    tickfont=dict(size=10)
                ),
                angularaxis=dict(
                    tickfont=dict(size=11)
                )
            ),
            showlegend=True,
            title="Comparação Normalizada entre Escritórios (0-1)",
            height=600
        )
        
        st.plotly_chart(fig_radar, use_container_width=True)
        
        # Tabela com valores reais para referência
        st.subheader("📋 Valores Reais para Referência")
        df_comparacao = df_radar[df_radar["Escritório"].isin(escritorios_selecionados)].copy()
        
        # Formatar valores para exibição
        for col in colunas_indicadores:
            if col == "Valor Contratado":
                df_comparacao[col] = df_comparacao[col].apply(lambda x: formatar_valor(x, 'moeda'))
            else:
                df_comparacao[col] = df_comparacao[col].apply(formatar_valor)
        
        st.dataframe(df_comparacao, use_container_width=True)
        
    else:
        st.info("👆 Selecione pelo menos um escritório para visualizar a comparação.")

# --- RODAPÉ ---
st.markdown("---")
st.caption("Dashboard de Contratações Agro - Desenvolvido com Streamlit")