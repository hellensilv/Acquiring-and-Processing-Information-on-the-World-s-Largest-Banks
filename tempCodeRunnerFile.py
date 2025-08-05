# Importação das bibliotecas necessárias
import pandas as pd
import requests
from bs4 import BeautifulSoup
import sqlite3
from datetime import datetime

# Configurações iniciais
EXCHANGE_RATE_PATH = 'exchange_rate.csv'
OUTPUT_CSV_PATH = 'largest_banks_data.csv'
DB_NAME = 'Banks.db'
TABLE_NAME = 'Largest_banks'
LOG_FILE = 'code_log.txt'
URL = 'https://web.archive.org/web/20230908091635/https://en.wikipedia.org/wiki/List_of_largest_banks'
TABLE_ATTRIBS = ["Name", "MC_USD_Billion"]

# Tarefa 1: Função de log corrigida (com timestamp formatado corretamente)
def log_progress(message):
    """Registra o progresso do processo ETL com timestamp"""
    timestamp_format = '%Y-%m-%d %H:%M:%S'  # Formato ANO-MÊS-DIA HORA:MINUTO:SEGUNDO
    now = datetime.now()
    timestamp = now.strftime(timestamp_format)
    
    with open(LOG_FILE, 'a', encoding='utf-8') as f:  # Adicionado encoding UTF-8
        f.write(f'{timestamp} : {message}\n')

# Tarefa 2: Função de extração
def extract(url, table_attribs):
    """Extrai os maiores bancos por capitalização da Wikipedia"""
    log_progress('Extração de dados iniciada')
    
    html_page = requests.get(url).text
    soup = BeautifulSoup(html_page, 'html.parser')
    
    df = pd.DataFrame(columns=table_attribs)
    tables = soup.find_all('tbody')
    rows = tables[0].find_all('tr')
    
    for row in rows:
        if row.find('td') is not None:
            col = row.find_all('td')
            bank_name = col[1].find_all('a')[1]['title']
            market_cap = float(col[2].contents[0][:-1])
            
            data_dict = {
                "Name": bank_name,
                "MC_USD_Billion": market_cap
            }
            
            df1 = pd.DataFrame(data_dict, index=[0])
            df = pd.concat([df, df1], ignore_index=True)
    
    df = df.head(10)
    log_progress('Extração de dados concluída')
    return df

# Tarefa 3: Função de transformação
def transform(df, exchange_rate_path):
    """Transforma os dados adicionando colunas de moedas"""
    log_progress('Transformação de dados iniciada')
    
    exchange_rates = pd.read_csv(exchange_rate_path)
    rates = exchange_rates.set_index('Currency')['Rate'].to_dict()
    
    df['MC_GBP_Billion'] = [round(x * rates['GBP'], 2) for x in df['MC_USD_Billion']]
    df['MC_EUR_Billion'] = [round(x * rates['EUR'], 2) for x in df['MC_USD_Billion']]
    df['MC_INR_Billion'] = [round(x * rates['INR'], 2) for x in df['MC_USD_Billion']]
    
    log_progress('Transformação de dados concluída')
    return df

# Tarefa 4: Função para salvar em CSV (com separador por vírgulas e UTF-8)
def load_to_csv(df, output_path):
    """Salva os dados em arquivo CSV formatado corretamente"""
    log_progress('Salvando dados em CSV')
    df.to_csv(output_path, index=False, sep=',', encoding='utf-8')  # Corrigido sep e encoding
    log_progress('Dados salvos em CSV com sucesso')

# Tarefa 5: Função para salvar no banco de dados
def load_to_db(df, sql_connection, table_name):
    """Salva os dados no banco de dados"""
    log_progress('Carregando dados para o banco de dados')
    df.to_sql(table_name, sql_connection, if_exists='replace', index=False)
    log_progress('Dados carregados no banco de dados com sucesso')

# Tarefa 6: Função para executar consultas
def run_query(query_statement, sql_connection):
    """Executa consultas no banco de dados"""
    print(f"Executando consulta: {query_statement}")
    query_output = pd.read_sql(query_statement, sql_connection)
    print(query_output)

# Fluxo principal do programa
if __name__ == "__main__":
    try:
        # Inicialização
        log_progress('Preliminares concluídas. Iniciando o processo ETL')
        
        # Extração
        extracted_data = extract(URL, TABLE_ATTRIBS)
        print("Dados extraídos:")
        print(extracted_data.to_string(index=False))
        
        # Transformação
        transformed_data = transform(extracted_data, EXCHANGE_RATE_PATH)
        print("\nDados transformados:")
        print(transformed_data.to_string(index=False))
        
        # Valor específico para o quiz (5º banco em EUR)
        print("\nValor para o quiz (MC_EUR_Billion do 5º banco):")
        print(transformed_data['MC_EUR_Billion'][4])
        
        # Carregamento para CSV
        load_to_csv(transformed_data, OUTPUT_CSV_PATH)
        
        # Conexão com o banco de dados
        conn = sqlite3.connect(DB_NAME)
        log_progress('Conexão SQL iniciada')
        
        # Carregamento para o banco de dados
        load_to_db(transformed_data, conn, TABLE_NAME)
        
        # Execução das consultas
        log_progress('Executando consultas')
        run_query("SELECT * FROM Largest_banks", conn)
        run_query("SELECT AVG(MC_GBP_Billion) FROM Largest_banks", conn)
        run_query("SELECT Name FROM Largest_banks LIMIT 5", conn)
        
        # Fechar conexão
        conn.close()
        log_progress('Conexão com o Servidor fechada')
        log_progress('Processo Completo')
        
    except Exception as e:
        log_progress(f'Erro durante a execução: {str(e)}')
        raise