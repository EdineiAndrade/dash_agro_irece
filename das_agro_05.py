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
            
            # Adicionar informações da unidade e escritório no nome da legenda
            if 'Unidade' in dados_entidade.columns and 'Escritório' in dados_entidade.columns:
                unidade = dados_entidade['Unidade'].iloc[0]
                escritorio = dados_entidade['Escritório'].iloc[0]
                nome_legenda = f"{entidade} ({unidade} - {escritorio})"
            else:
                nome_legenda = entidade
            
            fig_radar.add_trace(go.Scatterpolar(
                r=valores,
                theta=categorias,
                fill='toself' if len(entidades_selecionadas) == 1 else 'none',
                name=nome_legenda,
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
    
    # Preparar dados para radar chart
    df_radar_agente = df.groupby(["Escritório", "Unidade", "Agente"])[colunas_indicadores].sum().reset_index()
    
    # Criar uma coluna combinada para mostrar no selectbox
    df_radar_agente['Agente_Completo'] = df_radar_agente['Agente'] + ' | ' + df_radar_agente['Unidade'] + ' | ' + df_radar_agente['Escritório']
    
    # Inicializar session_state apenas uma vez
    if 'filtros_inicializados' not in st.session_state:
        st.session_state.filtro_escritorio = ""
        st.session_state.filtro_tipo_carteira = ""
        st.session_state.filtros_unidades = ["", "", ""]
        st.session_state.filtros_agentes = ["", "", ""]
        st.session_state.filtros_inicializados = True
    
    st.subheader("🎯 Filtros para Comparação")
    
    # Filtros de Escritório e Tipo Carteira (não resetam os demais)
    col_filtro1, col_filtro2 = st.columns(2)
    
    with col_filtro1:
        # Usar o valor atual do session_state como padrão
        escritorio_filtro = st.selectbox(
            "🏢 Escritório:",
            [""] + sorted(df["Escritório"].unique()),
            index=0,
            key="filtro_escritorio_comp"
        )
    
    with col_filtro2:
        tipo_carteira_filtro = st.selectbox(
            "🎯 Tipo Carteira:",
            [""] + sorted(df["Tipo Carteira"].unique()),
            index=0,
            key="filtro_tipo_carteira"
        )
    
    # Aplicar filtros de escritório e tipo carteira para limitar unidades e agentes
    df_filtrado = df.copy()
    if escritorio_filtro:
        df_filtrado = df_filtrado[df_filtrado["Escritório"] == escritorio_filtro]
    if tipo_carteira_filtro:
        df_filtrado = df_filtrado[df_filtrado["Tipo Carteira"] == tipo_carteira_filtro]
    
    # Obter listas filtradas
    unidades_filtradas = sorted(df_filtrado["Unidade"].unique())
    agentes_filtrados_completos = sorted(df_radar_agente[
        (df_radar_agente["Escritório"].isin(df_filtrado["Escritório"].unique())) &
        (df_radar_agente["Unidade"].isin(df_filtrado["Unidade"].unique()))
    ]['Agente_Completo'].unique())
    
    st.write("**🗂️ Filtros por Unidade e Agente:**")
    
    # Grupo 1: Unidade 1 + Agente 1
    col_uni1, col_ag1 = st.columns(2)
    
    with col_uni1:
        # Unidade 1 - filtrar apenas unidades disponíveis
        unidade1 = st.selectbox(
            "Unidade 1:",
            [""] + unidades_filtradas,
            index=0,
            key="filtro_unidade1"
        )
    
    with col_ag1:
        # Agente 1 - filtrar apenas agentes da unidade 1
        if unidade1:
            agentes_unidade1 = sorted(df_radar_agente[
                df_radar_agente["Unidade"] == unidade1
            ]['Agente_Completo'].unique())
        else:
            agentes_unidade1 = agentes_filtrados_completos
        
        # Usar session_state para manter a seleção anterior
        agente1_completo = st.selectbox(
            "Agente 1:",
            [""] + agentes_unidade1,
            index=0,
            key="filtro_agente1"
        )
    
    # Grupo 2: Unidade 2 + Agente 2
    col_uni2, col_ag2 = st.columns(2)
    
    with col_uni2:
        # Unidade 2 - filtrar apenas unidades disponíveis
        unidade2 = st.selectbox(
            "Unidade 2:",
            [""] + unidades_filtradas,
            index=0,
            key="filtro_unidade2"
        )
    
    with col_ag2:
        # Agente 2 - filtrar apenas agentes da unidade 2
        if unidade2:
            agentes_unidade2 = sorted(df_radar_agente[
                df_radar_agente["Unidade"] == unidade2
            ]['Agente_Completo'].unique())
        else:
            agentes_unidade2 = agentes_filtrados_completos
        
        agente2_completo = st.selectbox(
            "Agente 2:",
            [""] + agentes_unidade2,
            index=0,
            key="filtro_agente2"
        )
    
    # Grupo 3: Unidade 3 + Agente 3
    col_uni3, col_ag3 = st.columns(2)
    
    with col_uni3:
        # Unidade 3 - filtrar apenas unidades disponíveis
        unidade3 = st.selectbox(
            "Unidade 3:",
            [""] + unidades_filtradas,
            index=0,
            key="filtro_unidade3"
        )
    
    with col_ag3:
        # Agente 3 - filtrar apenas agentes da unidade 3
        if unidade3:
            agentes_unidade3 = sorted(df_radar_agente[
                df_radar_agente["Unidade"] == unidade3
            ]['Agente_Completo'].unique())
        else:
            agentes_unidade3 = agentes_filtrados_completos
        
        agente3_completo = st.selectbox(
            "Agente 3:",
            [""] + agentes_unidade3,
            index=0,
            key="filtro_agente3"
        )
    
    # Coletar todos os agentes selecionados
    agentes_selecionados_completos = []
    for agente_completo in [agente1_completo, agente2_completo, agente3_completo]:
        if agente_completo:
            agentes_selecionados_completos.append(agente_completo)
    
    # Limitar a 6 agentes no máximo para não sobrecarregar o gráfico
    if len(agentes_selecionados_completos) > 6:
        st.warning(f"⚠️ Muitos agentes selecionados ({len(agentes_selecionados_completos)}). Mostrando apenas os primeiros 6.")
        agentes_selecionados_completos = agentes_selecionados_completos[:6]
    
    # Extrair apenas o nome do agente (sem unidade/escritório) para buscar no DataFrame
    agentes_selecionados_nomes = []
    for agente_completo in agentes_selecionados_completos:
        # Extrair apenas o nome do agente (parte antes do primeiro "|")
        nome_agente = agente_completo.split(' | ')[0]
        agentes_selecionados_nomes.append(nome_agente)
    
    # Normalizar os dados para radar chart (0-1)
    df_normalizado_agente = df_radar_agente.copy()
    for coluna in colunas_indicadores:
        if coluna not in ["Escritório", "Unidade", "Agente", "Agente_Completo"]:
            max_val = df_normalizado_agente[coluna].max()
            if max_val > 0:
                df_normalizado_agente[coluna] = df_normalizado_agente[coluna] / max_val
    
    if len(agentes_selecionados_nomes) >= 1:
        st.subheader("📊 Radar Chart - Comparação Normalizada")
        
        # Mostrar agentes que serão comparados
        st.info(f"**Agentes selecionados para comparação:** {', '.join(agentes_selecionados_completos)}")
        
        # Criar radar chart
        fig_radar_agente = criar_radar_chart(
            df_normalizado_agente, 
            agentes_selecionados_nomes, 
            "Agente",
            "Comparação Normalizada entre Agentes (0-1)"
        )
        
        if fig_radar_agente:
            st.plotly_chart(fig_radar_agente, use_container_width=True)
        
        # Tabela com valores reais
        st.subheader("📋 Valores Reais para Referência")
        df_comparacao_agente = df_radar_agente[df_radar_agente["Agente"].isin(agentes_selecionados_nomes)].copy()
        
        # Formatar valores para exibição
        for col in colunas_indicadores:
            if col == "Valor Contratado":
                df_comparacao_agente[col] = df_comparacao_agente[col].apply(lambda x: formatar_valor(x, 'moeda'))
            else:
                df_comparacao_agente[col] = df_comparacao_agente[col].apply(formatar_valor)
        
        # Ordenar pela ordem de seleção
        ordem_agentes = []
        for agente_completo in agentes_selecionados_completos:
            nome_agente = agente_completo.split(' | ')[0]
            ordem_agentes.append(nome_agente)
        
        # Criar uma coluna de ordenação
        df_comparacao_agente['Ordem'] = df_comparacao_agente['Agente'].apply(
            lambda x: ordem_agentes.index(x) if x in ordem_agentes else len(ordem_agentes)
        )
        df_comparacao_agente = df_comparacao_agente.sort_values('Ordem').drop('Ordem', axis=1)
        
        st.dataframe(df_comparacao_agente[["Escritório", "Unidade", "Agente"] + colunas_indicadores], use_container_width=True)
        
    else:
        st.info("👆 Selecione pelo menos um agente para visualizar a comparação.")

# --- RODAPÉ ---
st.markdown("---")
st.caption(f"📅 Dados carregados do Supabase em {datetime.now().strftime('%d/%m/%Y %H:%M')}")
st.caption("Dashboard de Contratações Agro - Desenvolvido com Streamlit + Supabase")