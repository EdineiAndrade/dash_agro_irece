import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import os
from supabase import create_client
from dotenv import load_dotenv
from datetime import datetime

# --- CONFIGURAÇÃO INICIAL ---
st.set_page_config(page_title="📊 Dashboard Agro", layout="wide")

# --- CONEXÃO COM SUPABASE ---
load_dotenv()

def conectar_supabase():
    """Conecta com o Supabase e retorna o cliente"""
    try:
        SUPABASE_URL = os.getenv('SUPABASE_URL')
        SUPABASE_KEY = os.getenv('SUPABASE_KEY')
        
        if not SUPABASE_URL or not SUPABASE_KEY:
            st.error("❌ Variáveis de ambiente SUPABASE_URL e SUPABASE_KEY não encontradas.")
            return None
        
        supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
        return supabase
    except Exception as e:
        st.error(f"❌ Erro ao conectar com Supabase: {e}")
        return None

def carregar_dados_supabase():
    """Carrega os dados da tabela contratacoes_agro do Supabase"""
    try:
        supabase = conectar_supabase()
        if supabase is None:
            return None
        
        # Buscar todos os dados da tabela
        response = supabase.table('contratacoes_agro').select('*').execute()
        
        if hasattr(response, 'data') and response.data:
            df = pd.DataFrame(response.data)
            return df
        else:
            st.error("❌ Nenhum dado encontrado na tabela do Supabase.")
            return None
            
    except Exception as e:
        st.error(f"❌ Erro ao carregar dados do Supabase: {e}")
        return None

# --- CARREGAR DADOS ---
df = carregar_dados_supabase()

if df is None:
    st.error("❌ Não foi possível carregar os dados do Supabase.")
    st.stop()

# Limpar e preparar os dados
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
    if pd.isna(valor) or valor is None:
        return "0"
    
    try:
        valor = float(valor)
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
    except (ValueError, TypeError):
        return "0"

# --- FUNÇÃO PARA CRIAR RADAR CHART ---
def criar_radar_chart(df_dados, entidades_selecionadas, nome_entidade, titulo):
    """Cria um gráfico de radar para comparação"""
    if len(entidades_selecionadas) < 1:
        return None
    
    fig_radar = go.Figure()
    
    # Cores para as linhas
    cores = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd', '#8c564b']
    
    for i, entidade in enumerate(entidades_selecionadas):
        dados_entidade = df_dados[df_dados[nome_entidade] == entidade]
        
        if not dados_entidade.empty:
            valores = []
            for col in colunas_indicadores:
                valor = dados_entidade[col].iloc[0]
                # Garantir que o valor seja numérico
                try:
                    valores.append(float(valor) if pd.notna(valor) else 0)
                except (ValueError, TypeError):
                    valores.append(0)
            
            # Fechar o radar (repetir o primeiro valor no final)
            valores.append(valores[0])
            
            # Nomes dos eixos com abreviações
            categorias = [abreviacoes[col] for col in colunas_indicadores]
            categorias.append(categorias[0])  # Fechar o radar
            
            fig_radar.add_trace(go.Scatterpolar(
                r=valores,
                theta=categorias,
                fill='toself' if len(entidades_selecionadas) == 1 else 'none',
                name=entidade,
                line=dict(color=cores[i % len(cores)], width=3),
                opacity=0.8
            ))
    
    fig_radar.update_layout(
        polar=dict(
            radialaxis=dict(
                visible=True,
                range=[0, max([max(trace.r) for trace in fig_radar.data]) * 1.1 if fig_radar.data else 1],
                tickfont=dict(size=10)
            ),
            angularaxis=dict(
                tickfont=dict(size=11)
            )
        ),
        showlegend=True,
        title=titulo,
        height=500,
        margin=dict(l=50, r=50, t=80, b=50)
    )
    
    return fig_radar

# --- LIMPEZA DOS DADOS ---
df = df.dropna(subset=["Escritório", "Unidade", "Agente"], how="any")

# Converter colunas numéricas para float (caso venham como string do Supabase)
for coluna in colunas_indicadores:
    if coluna in df.columns:
        df[coluna] = pd.to_numeric(df[coluna], errors='coerce').fillna(0)

# --- APLICAÇÃO STREAMLIT ---
st.title("🌾 Dashboard de Contratações - Agro (Supabase)")

# Manter apenas as abas Agente e Comparação Agentes
tabs = st.tabs(["👨‍🌾 Agente", "👥 Comp. Agentes"])

# ==========================================================
# 1️⃣ ABA - AGENTE
# ==========================================================
with tabs[0]:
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

    # Agrupar dados
    df_agente_grouped = (
        df_agente.groupby(["Escritório", "Unidade", "Agente"])[colunas_indicadores]
        .sum()
        .reset_index()
    )

    # Mostrar métricas resumidas
    if not df_agente_grouped.empty:
        total_oper = df_agente_grouped["Oper. Contrat."].sum()
        total_valor = df_agente_grouped["Valor Contratado"].sum()
        total_custeio = df_agente_grouped["Contrat. Custeio"].sum()
        total_jovem = df_agente_grouped["Contrat.  Jovem"].sum()
        total_melh = df_agente_grouped["Contrat. Melhorias Sanitárias"].sum()
        total_quintal = df_agente_grouped["Contrat. Quintais Produtivos"].sum()

        col1, col2, c3, c4, c5, c6 = st.columns(6)
        col1.metric("💼 Operações", formatar_valor(total_oper))
        col2.metric("💰 Valor", formatar_valor(total_valor, 'moeda'))
        c3.metric("🏦 Custeio", formatar_valor(total_custeio))
        c4.metric("🧑 Jovem", formatar_valor(total_jovem))
        c5.metric("🚰 Melh. Sanit.", formatar_valor(total_melh))
        c6.metric("🌱 Quintais", formatar_valor(total_quintal))

    # Gráfico de barras
    if not df_agente_grouped.empty:
        df_melt = df_agente_grouped.melt(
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
        df_agente_display = df_agente_grouped.copy()
        for col in colunas_indicadores:
            if col == "Valor Contratado":
                df_agente_display[col] = df_agente_display[col].apply(lambda x: formatar_valor(x, 'moeda'))
            else:
                df_agente_display[col] = df_agente_display[col].apply(formatar_valor)
        
        st.dataframe(df_agente_display, use_container_width=True)
    else:
        st.info("ℹ️ Nenhum dado encontrado com os filtros selecionados.")

# ==========================================================
# 2️⃣ ABA - COMPARAÇÃO AGENTES
# ==========================================================
with tabs[1]:
    st.header("👥 Comparação entre Agentes")
    
    # Filtros hierárquicos
    col_filtro1, col_filtro2 = st.columns(2)
    
    with col_filtro1:
        escritorio_filtro_agente = st.selectbox(
            "Selecione o Escritório:",
            [""] + sorted(df["Escritório"].unique()),
            key="comp_agente_escritorio"
        )
    
    with col_filtro2:
        if escritorio_filtro_agente:
            unidades_disponiveis_agente = [""] + sorted(df[df["Escritório"] == escritorio_filtro_agente]["Unidade"].unique())
        else:
            unidades_disponiveis_agente = [""] + sorted(df["Unidade"].unique())
        
        unidade_filtro_agente = st.selectbox(
            "Selecione a Unidade:",
            unidades_disponiveis_agente,
            key="comp_agente_unidade"
        )
    
    # Preparar dados para radar chart
    df_radar_agente = df.groupby(["Escritório", "Unidade", "Agente"])[colunas_indicadores].sum().reset_index()
    
    # Aplicar filtros
    if escritorio_filtro_agente:
        df_radar_agente = df_radar_agente[df_radar_agente["Escritório"] == escritorio_filtro_agente]
    
    if unidade_filtro_agente:
        df_radar_agente = df_radar_agente[df_radar_agente["Unidade"] == unidade_filtro_agente]
    
    # Obter agentes disponíveis após filtros
    agentes_disponiveis_comp = sorted(df_radar_agente["Agente"].unique())
    
    if not agentes_disponiveis_comp:
        st.warning("⚠️ Nenhum agente encontrado com os filtros selecionados.")
    else:
        # Normalizar os dados para radar chart (0-1)
        df_normalizado_agente = df_radar_agente.copy()
        for coluna in colunas_indicadores:
            if coluna not in ["Escritório", "Unidade", "Agente"]:
                max_val = df_normalizado_agente[coluna].max()
                if max_val > 0:
                    df_normalizado_agente[coluna] = df_normalizado_agente[coluna] / max_val
        
        # Seleção de agentes para comparação
        st.subheader("Seleção de Agentes para Comparação")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            agente1 = st.selectbox(
                "Primeiro Agente:",
                agentes_disponiveis_comp,
                index=0 if len(agentes_disponiveis_comp) > 0 else None,
                key="comp_agente1"
            )
        
        with col2:
            agente2 = st.selectbox(
                "Segundo Agente:",
                [""] + [a for a in agentes_disponiveis_comp if a != agente1],
                index=0,
                key="comp_agente2"
            )
        
        with col3:
            agente3 = st.selectbox(
                "Terceiro Agente (opcional):",
                [""] + [a for a in agentes_disponiveis_comp if a != agente1 and a != agente2],
                index=0,
                key="comp_agente3"
            )
        
        # Lista de agentes selecionados
        agentes_selecionados = [agente1]
        if agente2:
            agentes_selecionados.append(agente2)
        if agente3:
            agentes_selecionados.append(agente3)
        
        if len(agentes_selecionados) >= 1:
            st.subheader("📊 Radar Chart - Comparação Normalizada")
            
            # Criar radar chart
            fig_radar_agente = criar_radar_chart(
                df_normalizado_agente, 
                agentes_selecionados, 
                "Agente",
                f"Comparação Normalizada entre Agentes (0-1){' - ' + escritorio_filtro_agente if escritorio_filtro_agente else ''}{' - ' + unidade_filtro_agente if unidade_filtro_agente else ''}"
            )
            
            if fig_radar_agente:
                st.plotly_chart(fig_radar_agente, use_container_width=True)
            
            # Tabela com valores reais
            st.subheader("📋 Valores Reais para Referência")
            df_comparacao_agente = df_radar_agente[df_radar_agente["Agente"].isin(agentes_selecionados)].copy()
            
            # Formatar valores para exibição
            for col in colunas_indicadores:
                if col == "Valor Contratado":
                    df_comparacao_agente[col] = df_comparacao_agente[col].apply(lambda x: formatar_valor(x, 'moeda'))
                else:
                    df_comparacao_agente[col] = df_comparacao_agente[col].apply(formatar_valor)
            
            st.dataframe(df_comparacao_agente[["Escritório", "Unidade", "Agente"] + colunas_indicadores], use_container_width=True)
            
        else:
            st.info("👆 Selecione pelo menos um agente para visualizar a comparação.")

# --- RODAPÉ ---
st.markdown("---")
st.caption(f"📅 Dados carregados do Supabase em {datetime.now().strftime('%d/%m/%Y %H:%M')}")
st.caption("Dashboard de Contratações Agro - Desenvolvido com Streamlit + Supabase")