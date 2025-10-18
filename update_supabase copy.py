import pandas as pd
import os
from supabase import create_client
from datetime import datetime
import sys
def upload_excel_to_supabase(caminho_arquivo):
    """
    Faz upload dos dados do Excel para o Supabase
    """
    try:
        # Configurações do Supabase (substitua com suas credenciais)
        SUPABASE_URL = "https://zbxpeeagucewiocsqmki.supabase.co"
        SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InpieHBlZWFndWNld2lvY3NxbWtpIiwicm9sZSI6ImFub24iLCJpYXQiOjE3NDI5NTk1MDYsImV4cCI6MjA1ODUzNTUwNn0.ehtTe7AYimJAqC4J8B4lFUM8FyYlhGBZ1QwgoBsQzzo"
        
        supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
        
        # Ler arquivo Excel
        print("📁 Lendo arquivo Excel...")
        df = pd.read_excel(caminho_arquivo)
        df.columns = df.columns.str.strip()
        
        # Adicionar coluna de data do upload
        data_upload = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        df['data_upload'] = data_upload
        
        # COLUNAS QUE SERÃO USADAS NO DASHBOARD (baseado no seu Excel)
        colunas_para_upload = [
            "Escritório", "Polo", "Unidade", "Agente", 
            "Oper. Contrat.", "Valor Contratado", "Contrat. Custeio",
            "Contrat.  Jovem", "Contrat. Melhorias Sanitárias", 
            "Contrat. Quintais Produtivos", "data_upload"
        ]
        
        # Verificar e selecionar apenas as colunas necessárias
        colunas_existentes = [col for col in colunas_para_upload if col in df.columns]
        colunas_faltantes = [col for col in colunas_para_upload if col not in df.columns and col != "data_upload"]
        
        if colunas_faltantes:
            print(f"⚠️  Colunas faltantes: {colunas_faltantes}")
        
        # Selecionar apenas as colunas existentes
        df = df[colunas_existentes]
        
        # LIMPEZA E CONVERSÃO DE DADOS
        print("🔧 Realizando limpeza dos dados...")
        
        # 1. Corrigir vírgulas como separador decimal
        colunas_numericas = [
            "Oper. Contrat.", "Valor Contratado", "Contrat. Custeio",
            "Contrat.  Jovem", "Contrat. Melhorias Sanitárias", 
            "Contrat. Quintais Produtivos"
        ]
        
        for coluna in colunas_numericas:
            if coluna in df.columns:
                # Converter para string, substituir vírgula por ponto e converter para float
                df[coluna] = df[coluna].astype(str).str.replace(',', '.', regex=False)
                # Remover caracteres não numéricos exceto ponto e sinal negativo
                df[coluna] = df[coluna].str.replace(r'[^\d.-]', '', regex=True)
                # Converter para numérico, forçando erros para NaN
                df[coluna] = pd.to_numeric(df[coluna], errors='coerce')
                # Preencher NaN com 0
                df[coluna] = df[coluna].fillna(0)
                print(f"✅ Coluna {coluna} convertida para numérico")
        
        # 2. Limpeza de textos
        colunas_texto = ["Escritório", "Polo", "Unidade", "Agente"]
        for coluna in colunas_texto:
            if coluna in df.columns:
                df[coluna] = df[coluna].astype(str).str.strip().fillna('NÃO INFORMADO')
        
        # 3. Remover linhas sem informações essenciais
        linhas_antes = len(df)
        df = df.dropna(subset=["Escritório", "Unidade", "Agente"], how='all')
        linhas_depois = len(df)
        print(f"📊 Linhas antes/depois da limpeza: {linhas_antes}/{linhas_depois}")
        
        # 4. Verificar dados
        print("\n📈 Resumo dos dados:")
        for coluna in colunas_numericas:
            if coluna in df.columns:
                print(f"   {coluna}: {df[coluna].sum():,.0f} (média: {df[coluna].mean():,.0f})")
        
        # Converter para dicionário para upload
        dados_para_upload = df.to_dict('records')
        
        print(f"\n📤 Enviando {len(dados_para_upload)} registros para o Supabase...")
        
        # Fazer upload em lotes se necessário (evitar timeout)
        batch_size = 100
        total_inseridos = 0
        
        for i in range(0, len(dados_para_upload), batch_size):
            batch = dados_para_upload[i:i + batch_size]
            response = supabase.table('metas_agentes').insert(batch).execute()
            total_inseridos += len(response.data)
            print(f"   ✅ Lote {i//batch_size + 1}: {len(batch)} registros")
        
        print(f"\n🎉 Upload concluído! {total_inseridos} registros inseridos no total.")
        print(f"📅 Data do upload: {data_upload}")
        
        return True
        
    except Exception as e:
        print(f"❌ Erro durante o upload: {str(e)}")
        import traceback
        print(f"🔍 Detalhes do erro: {traceback.format_exc()}")
        return False

def main():
   
    
    caminho_arquivo = r"C:\dash_agro\dados_pbi\carteiras\contratação_carteiras.xlsx"
    
    if not os.path.exists(caminho_arquivo):
        print(f"❌ Arquivo não encontrado: {caminho_arquivo}")
        sys.exit(1)
    
    print("🚀 Iniciando upload para Supabase...")
    print(f"📂 Arquivo: {caminho_arquivo}")
    
    sucesso = upload_excel_to_supabase(caminho_arquivo)
    
    if sucesso:
        print("🎉 Upload realizado com sucesso!")
    else:
        print("💥 Falha no upload.")
        

if __name__ == "__main__":
    main()