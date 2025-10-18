import pandas as pd
import os
from supabase import create_client
from datetime import datetime
import sys
import time
from dotenv import load_dotenv
import json
import re

# Carregar variáveis de ambiente
load_dotenv()

def criar_tabela_supabase(supabase, nome_tabela='contratacoes_agro'):
    """Cria a tabela no Supabase com todas as colunas necessárias"""
    try:
        print("🗂️ Criando tabela no Supabase...")
        
        # SQL para criar a tabela com todas as colunas
        sql = f"""
        CREATE TABLE IF NOT EXISTS {nome_tabela} (
            id BIGSERIAL PRIMARY KEY,
            "Escritório" TEXT,
            "Polo" TEXT,
            "Unidade" TEXT,
            "Carteira" TEXT,
            "Múltipla" TEXT,
            "Tipo Carteira" TEXT,
            "Agente" TEXT,
            "Data Admissão" TEXT,
            "Oper. Contrat." NUMERIC,
            "Meta Oper. Contrat." NUMERIC,
            "Oper. Contrat. %" NUMERIC,
            "Oper. Faltantes Período" NUMERIC,
            "Valor Contratado" NUMERIC,
            "Meta Valor Contrat." NUMERIC,
            "Realizado Valor %" NUMERIC,
            "Valores Faltantes Período" NUMERIC,
            "Ticket Médio" NUMERIC,
            "Produtividade Mês" NUMERIC,
            "Produtividade Período" NUMERIC,
            "Contrat. Custeio" NUMERIC,
            "Meta Custeio" NUMERIC,
            "Contrat. Custeio %" NUMERIC,
            "Contrat.  Jovem" NUMERIC,
            "Meta Jovem" NUMERIC,
            "Contrat. Jovem%" NUMERIC,
            "Ticket Jovem" NUMERIC,
            "Contrat. Mulher" NUMERIC,
            "Meta Mulher" NUMERIC,
            "Contrat. Mulher %" NUMERIC,
            "Contrat. Melhorias Sanitárias" NUMERIC,
            "Meta Melhorias Sanitárias" NUMERIC,
            "Contrat. Melhorias Sanitárias %" NUMERIC,
            "Contrat. Quintais Produtivos" NUMERIC,
            "Valor Quintais Produtivos" NUMERIC,
            "Ticket Mulher" NUMERIC,
            "data_dados" DATE,
            "data_upload" TIMESTAMP WITH TIME ZONE
        );
        """
        
        # Tentar executar via RPC
        try:
            supabase.rpc('exec_sql', {'sql': sql}).execute()
            print("✅ Tabela criada com sucesso via SQL")
        except Exception as e:
            print(f"⚠️  Não foi possível criar via SQL: {e}")
            print("🔄 Tentando método alternativo...")
            # Método alternativo: criar tabela inserindo um registro dummy
            registro_dummy = {
                "Escritório": "DUMMY",
                "Polo": "DUMMY",
                "Unidade": "DUMMY", 
                "Carteira": "0",
                "Múltipla": "",
                "Tipo Carteira": "DUMMY",
                "Agente": "DUMMY",
                "Data Admissão": None,
                "Oper. Contrat.": 0,
                "Meta Oper. Contrat.": 0,
                "Oper. Contrat. %": 0,
                "Oper. Faltantes Período": 0,
                "Valor Contratado": 0,
                "Meta Valor Contrat.": 0,
                "Realizado Valor %": 0,
                "Valores Faltantes Período": 0,
                "Ticket Médio": 0,
                "Produtividade Mês": 0,
                "Produtividade Período": 0,
                "Contrat. Custeio": 0,
                "Meta Custeio": 0,
                "Contrat. Custeio %": 0,
                "Contrat.  Jovem": 0,
                "Meta Jovem": 0,
                "Contrat. Jovem%": 0,
                "Ticket Jovem": 0,
                "Contrat. Mulher": 0,
                "Meta Mulher": 0,
                "Contrat. Mulher %": 0,
                "Contrat. Melhorias Sanitárias": 0,
                "Meta Melhorias Sanitárias": 0,
                "Contrat. Melhorias Sanitárias %": 0,
                "Contrat. Quintais Produtivos": 0,
                "Valor Quintais Produtivos": 0,
                "Ticket Mulher": 0,
                "data_dados": datetime.now().date().isoformat(),
                "data_upload": datetime.now().isoformat()
            }
            
            supabase.table(nome_tabela).insert(registro_dummy).execute()
            # Deletar o registro dummy
            supabase.table(nome_tabela).delete().eq("Escritório", "DUMMY").execute()
            print("✅ Tabela criada com sucesso via registro dummy")
        
        return True
        
    except Exception as e:
        print(f"❌ Erro ao criar tabela: {e}")
        return False

def verificar_tabela_existe(supabase, nome_tabela='contratacoes_agro'):
    """Verifica se a tabela existe e tem as colunas necessárias"""
    try:
        # Tentar fazer uma consulta simples
        resultado = supabase.table(nome_tabela).select("id", count="exact").limit(1).execute()
        print("✅ Tabela existe.")
        
        # Verificar se data_dados existe
        try:
            supabase.table(nome_tabela).select("data_dados").limit(1).execute()
            print("✅ Coluna data_dados existe.")
            return True
        except:
            print("❌ Coluna data_dados não existe.")
            return False
            
    except Exception as e:
        print(f"❌ Tabela não existe: {e}")
        return False

def limpar_e_preparar_dataframe(df):
    """Limpa e prepara o DataFrame para upload"""
    df_clean = df.copy()
    
    print("🧹 Limpando e preparando DataFrame...")
    
    # 1. Preencher todos os valores vazios/NaN
    for coluna in df_clean.columns:
        if df_clean[coluna].dtype in ['int64', 'float64']:
            # Colunas numéricas - preencher com 0
            df_clean[coluna] = df_clean[coluna].fillna(0)
        else:
            # Colunas de texto - preencher com string vazia
            df_clean[coluna] = df_clean[coluna].fillna('')
    
    # 2. Converter colunas numéricas com vírgula para ponto
    colunas_numericas = [
        'Oper. Contrat.', 'Meta Oper. Contrat.', 'Oper. Contrat. %', 'Oper. Faltantes Período',
        'Valor Contratado', 'Meta Valor Contrat.', 'Realizado Valor %', 'Valores Faltantes Período',
        'Ticket Médio', 'Produtividade Mês', 'Produtividade Período', 'Contrat. Custeio',
        'Meta Custeio', 'Contrat. Custeio %', 'Contrat.  Jovem', 'Meta Jovem', 'Contrat. Jovem%',
        'Ticket Jovem', 'Contrat. Mulher', 'Meta Mulher', 'Contrat. Mulher %',
        'Contrat. Melhorias Sanitárias', 'Meta Melhorias Sanitárias', 'Contrat. Melhorias Sanitárias %',
        'Contrat. Quintais Produtivos', 'Valor Quintais Produtivos', 'Ticket Mulher'
    ]
    
    for coluna in colunas_numericas:
        if coluna in df_clean.columns:
            try:
                # Converter para string, substituir vírgula por ponto, converter para numérico
                df_clean[coluna] = df_clean[coluna].astype(str)
                df_clean[coluna] = df_clean[coluna].str.replace(',', '.', regex=False)
                df_clean[coluna] = df_clean[coluna].apply(
                    lambda x: re.sub(r'[^\d.-]', '', x) if isinstance(x, str) else x
                )
                df_clean[coluna] = pd.to_numeric(df_clean[coluna], errors='coerce').fillna(0)
                print(f"   ✅ {coluna} convertida")
            except Exception as e:
                print(f"   ⚠️  Erro em {coluna}: {e}")
                df_clean[coluna] = 0
    
    # 3. Adicionar colunas de data
    df_clean['data_dados'] = datetime.now().date().isoformat()
    df_clean['data_upload'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    print("✅ Colunas de data adicionadas")
    
    # 4. Garantir que todas as colunas de texto não sejam muito longas
    colunas_texto = df_clean.select_dtypes(include=['object']).columns
    for coluna in colunas_texto:
        df_clean[coluna] = df_clean[coluna].astype(str).str[:500]
    
    # 5. Converter datas para string
    colunas_data = df_clean.select_dtypes(include=['datetime64']).columns
    for coluna in colunas_data:
        df_clean[coluna] = df_clean[coluna].apply(
            lambda x: x.strftime('%Y-%m-%d') if pd.notna(x) else ''
        )
    
    print(f"📊 DataFrame preparado: {len(df_clean)} linhas, {len(df_clean.columns)} colunas")
    return df_clean

def upload_excel_to_supabase(caminho_arquivo):
    """
    Faz upload dos dados do Excel para o Supabase
    """
    try:
        # Configurações do Supabase
        SUPABASE_URL = os.getenv('SUPABASE_URL')
        SUPABASE_KEY = os.getenv('SUPABASE_KEY')
        
        if not SUPABASE_URL or not SUPABASE_KEY:
            print("❌ Variáveis de ambiente não encontradas.")
            return False
        
        print(f"🔗 Conectando ao Supabase...")
        supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
        
        # Ler arquivo Excel
        print("📁 Lendo arquivo Excel...")
        df = pd.read_excel(caminho_arquivo)
        print(f"📊 Arquivo carregado: {len(df)} linhas, {len(df.columns)} colunas")
        
        # Limpar e preparar DataFrame
        df_preparado = limpar_e_preparar_dataframe(df)
        
        # Verificar e criar tabela se necessário
        if not verificar_tabela_existe(supabase):
            print("🔄 Criando tabela...")
            if not criar_tabela_supabase(supabase):
                print("❌ Não foi possível criar a tabela.")
                return False
        
        # Converter para dicionário
        print("🔄 Convertendo para formato de upload...")
        dados_para_upload = df_preparado.to_dict('records')
        
        # Verificar primeiro registro
        if len(dados_para_upload) > 0:
            primeiro_registro = dados_para_upload[0]
            print(f"🔍 Primeiro registro - data_dados: {primeiro_registro.get('data_dados')}")
            print(f"🔍 Colunas disponíveis: {list(primeiro_registro.keys())[:5]}...")
        
        # Fazer upload
        print(f"📤 Enviando {len(dados_para_upload)} registros...")
        
        total_inseridos = 0
        batch_size = 50
        
        for i in range(0, len(dados_para_upload), batch_size):
            batch = dados_para_upload[i:i + batch_size]
            lote_num = i//batch_size + 1
            total_lotes = (len(dados_para_upload) + batch_size - 1) // batch_size
            
            try:
                response = supabase.table('contratacoes_agro').insert(batch).execute()
                registros_inseridos = len(response.data)
                total_inseridos += registros_inseridos
                print(f"   ✅ Lote {lote_num}/{total_lotes}: {registros_inseridos} registros")
                
            except Exception as batch_error:
                print(f"   ⚠️  Erro no lote {lote_num}: {batch_error}")
                print("   🔄 Tentando inserir um por um...")
                
                # Inserir um por um
                for j, registro in enumerate(batch):
                    try:
                        # Garantir que todos os valores estão presentes
                        registro_completo = {
                            "Escritório": registro.get("Escritório", ""),
                            "Polo": registro.get("Polo", ""),
                            "Unidade": registro.get("Unidade", ""),
                            "Carteira": registro.get("Carteira", ""),
                            "Múltipla": registro.get("Múltipla", ""),
                            "Tipo Carteira": registro.get("Tipo Carteira", ""),
                            "Agente": registro.get("Agente", ""),
                            "Data Admissão": registro.get("Data Admissão", ""),
                            "Oper. Contrat.": registro.get("Oper. Contrat.", 0),
                            "Meta Oper. Contrat.": registro.get("Meta Oper. Contrat.", 0),
                            "Oper. Contrat. %": registro.get("Oper. Contrat. %", 0),
                            "Oper. Faltantes Período": registro.get("Oper. Faltantes Período", 0),
                            "Valor Contratado": registro.get("Valor Contratado", 0),
                            "Meta Valor Contrat.": registro.get("Meta Valor Contrat.", 0),
                            "Realizado Valor %": registro.get("Realizado Valor %", 0),
                            "Valores Faltantes Período": registro.get("Valores Faltantes Período", 0),
                            "Ticket Médio": registro.get("Ticket Médio", 0),
                            "Produtividade Mês": registro.get("Produtividade Mês", 0),
                            "Produtividade Período": registro.get("Produtividade Período", 0),
                            "Contrat. Custeio": registro.get("Contrat. Custeio", 0),
                            "Meta Custeio": registro.get("Meta Custeio", 0),
                            "Contrat. Custeio %": registro.get("Contrat. Custeio %", 0),
                            "Contrat.  Jovem": registro.get("Contrat.  Jovem", 0),
                            "Meta Jovem": registro.get("Meta Jovem", 0),
                            "Contrat. Jovem%": registro.get("Contrat. Jovem%", 0),
                            "Ticket Jovem": registro.get("Ticket Jovem", 0),
                            "Contrat. Mulher": registro.get("Contrat. Mulher", 0),
                            "Meta Mulher": registro.get("Meta Mulher", 0),
                            "Contrat. Mulher %": registro.get("Contrat. Mulher %", 0),
                            "Contrat. Melhorias Sanitárias": registro.get("Contrat. Melhorias Sanitárias", 0),
                            "Meta Melhorias Sanitárias": registro.get("Meta Melhorias Sanitárias", 0),
                            "Contrat. Melhorias Sanitárias %": registro.get("Contrat. Melhorias Sanitárias %", 0),
                            "Contrat. Quintais Produtivos": registro.get("Contrat. Quintais Produtivos", 0),
                            "Valor Quintais Produtivos": registro.get("Valor Quintais Produtivos", 0),
                            "Ticket Mulher": registro.get("Ticket Mulher", 0),
                            "data_dados": registro.get("data_dados", datetime.now().date().isoformat()),
                            "data_upload": registro.get("data_upload", datetime.now().isoformat())
                        }
                        
                        response = supabase.table('contratacoes_agro').insert(registro_completo).execute()
                        total_inseridos += 1
                        
                        if (j + 1) % 10 == 0:
                            print(f"      📦 {j + 1}/{len(batch)} registros inseridos")
                            
                    except Exception as reg_error:
                        print(f"      ❌ Erro no registro {j+1}: {reg_error}")
            
            time.sleep(0.5)
        
        print(f"\n🎉 Upload concluído!")
        print(f"📈 Total de registros inseridos: {total_inseridos}")
        print(f"📅 Data: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
        
        return total_inseridos > 0
        
    except Exception as e:
        print(f"❌ Erro durante o upload: {str(e)}")
        import traceback
        print(f"🔍 Detalhes: {traceback.format_exc()}")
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
        print("\n🎉 Upload realizado com sucesso!")
    else:
        print("\n💥 Falha no upload.")
       

if __name__ == "__main__":
    main()