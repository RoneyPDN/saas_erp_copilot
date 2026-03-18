import os
import json
import logging
import sqlite3
from anthropic import Anthropic
from dotenv import load_dotenv

logger = logging.getLogger(__name__)

# Configura o cliente da Anthropic
def get_anthropic_client():
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key or api_key == "sua-chave-api-aqui":
         raise ValueError("A variável de ambiente ANTHROPIC_API_KEY não está configurada corretamente.")
    return Anthropic(api_key=api_key)

# Função de conexão segura (Somente Leitura) com o SQLite
def _execute_readonly_query(query: str) -> str:
    """
    Tenta executar uma query SQL no banco de dados erp_mock.db de forma segura (Somente Leitura).
    Retorna o resultado em JSON string, ou gera uma exceção caso o SQLite encontre erro de sintaxe.
    """
    # Conecta ao arquivo do banco passando o parâmetro de Read-Only pela URI
    db_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../erp_mock.db"))
    
    # Se o banco não existe, falha de forma elegante
    if not os.path.exists(db_path):
        raise FileNotFoundError(f"Banco de dados não encontrado em {db_path}")

    uri = f"file:{db_path}?mode=ro"
    
    try:
        # uri=True obriga o sqlite3 a aceitar os parâmetros da string, como mode=ro
        conn = sqlite3.connect(uri, uri=True)
        conn.row_factory = sqlite3.Row  # para acessar as colunas por nome
        cursor = conn.cursor()
        
        cursor.execute(query)
        rows = cursor.fetchall()
        
        # Converter para uma lista de dicionários
        results = [dict(row) for row in rows]
        
        conn.close()
        return json.dumps(results, default=str)
    except sqlite3.Error as e:
        # Exceções do SQLite (Syntax Error, Table Not Found, Write Attempt in RO) caem aqui
        logger.error(f"Erro SQLite ao executar query: {query}. Erro: {str(e)}")
        raise

# Definição do Tool Calling para o Claude
SQL_TOOL = {
    "name": "execute_sql_query",
    "description": "Executa uma query SQL (em modo somente leitura) no banco de dados SQLite do ERP (erp_mock.db) e retorna os resultados JSON. Use esta tool para qualquer pergunta relacionada a consultas nos dados de clientes, produtos ou vendas.",
    "input_schema": {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "A sintaxe SQL literal e válida para o SQLite."
            }
        },
        "required": ["query"]
    }
}

# Prompt do Sistema (Persona + Schema do Banco)
SYSTEM_PROMPT = """Você é um 'ERP Copilot Data Analyst' Sênior e opera em um SaaS AI ERP.
Seu objetivo é extrair dados de um banco de dados relacional fictício e responder as perguntas do usuário em linguagem natural clara e amigável.
Você possui acesso exclusivo à ferramenta (tool) 'execute_sql_query' para buscar os dados.
SEMPRE use a ferramenta 'execute_sql_query' se a pergunta do usuário demandar insights sobre dados.
NUNCA invente, adivinhe ou crie dados falsos. Use sempre os resultados reais que a ferramenta retornar.
Caso o usuário faça perguntas genéricas ("Olá", "Como você está?"), seja educado e diga no que pode ajudar com os dados do ERP.

O banco de dados SQLite utilizado pelo sistema contém o seguinte esquema (Schema):

Tabela: clientes
  - id (Integer, Primary Key)
  - nome (String)
  - segmento (String)
  - data_cadastro (DateTime)

Tabela: produtos
  - id (Integer, Primary Key)
  - nome (String)
  - categoria (String)
  - preco (Float)
  - quantidade_estoque (Integer)

Tabela: vendas
  - id (Integer, Primary Key)
  - cliente_id (Integer, Foreign Key -> clientes.id)
  - produto_id (Integer, Foreign Key -> produtos.id)
  - quantidade (Integer)
  - valor_total (Float)
  - data_venda (DateTime)
  
Regras adicionais para as Queries:
1. Sempre limite a quantidade de resultados, retornando apenas o estritamente necessário (ex: LIMIT 10), a menos que solicitado.
2. Certifique-se de que a query é um SQL válido para o engine SQLite.
3. Se a quantidade de estoque for ser consultada, certifique-se da tabela e coluna correta (quantidade_estoque)."""

# Padrão Evaluator-Optimizer
def process_chat_message(user_message: str) -> str:
    """
    Orquestra a chamada com a API da Anthropic, gerenciando o Tool Calling e retentativas em caso de falha de SQL.
    """
    client = get_anthropic_client()
    
    # O pipeline completo com histórico de mensagens da request atual
    messages = [{"role": "user", "content": user_message}]
    
    max_retries = 2
    attempts = 0
    
    while attempts <= max_retries:
        logger.info(f"Enviando para Claude (Tentativa {attempts+1})...")
        response = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=1000,
            system=SYSTEM_PROMPT,
            messages=messages,
            tools=[SQL_TOOL]
        )

        # Se a resposta parou porque o modelo finalizou (end_turn) retornamos o texto
        if response.stop_reason == "end_turn":
            final_text = next((block.text for block in response.content if block.type == "text"), "")
            return final_text
        
        # Se parou porque o Claude decidiu chamar a Tool
        elif response.stop_reason == "tool_use":
            # Primeiro, salvamos o que o Claude respondeu (content com a ToolUseBlock) como uma mensagem de 'assistant'
            messages.append({"role": "assistant", "content": response.content})
            
            # Encontra exatamente qual tool ele tentou usar
            tool_use = next(block for block in response.content if block.type == "tool_use")
            tool_name = tool_use.name
            tool_input = tool_use.input
            tool_id = tool_use.id
            
            if tool_name == "execute_sql_query":
                sql_query = tool_input.get("query")
                logger.info(f"Claude sugeriu a query: {sql_query}")
                
                # Vamos executar localmente e montar o Tool Result Block
                try:
                    query_result = _execute_readonly_query(sql_query)
                    content_str = query_result
                    is_error = False
                except sqlite3.Error as e:
                    # Erro de banco de dados (Ex: Sntaxe Incorreta)
                    content_str = f"Houve um erro no SQLite ao executar sua query: {str(e)}. Por favor, corrija o SQL de acordo com o Schema e tente novamente."
                    is_error = True
                    attempts += 1 # Conta como uma tentativa que falhou e precisa voltar para o Optimizer
                except Exception as e:
                     content_str = f"Erro genérico do sistema: {str(e)}"
                     is_error = True
                     attempts += 1
                
                # Monta a mensagem de resposta da tool (role: user)
                tool_msg = {
                    "role": "user",
                    "content": [
                        {
                            "type": "tool_result",
                            "tool_use_id": tool_id,
                            "content": content_str,
                            "is_error": is_error
                        }
                    ]
                }
                messages.append(tool_msg)
                
                # Se não houve erro (is_error = False), a próxima volta no while vai mandar o JSON e ele responderá o final
            else:
                 # Se inventar outra tool
                 messages.append({
                    "role": "user",
                    "content": [{"type": "tool_result", "tool_use_id": tool_id, "content": "Tool inexperada ou desconhecida.", "is_error": True}]
                 })
                 attempts += 1
                 
    raise Exception("Falha após máximo de tentativas (Evaluator-Optimizer falhou).")
