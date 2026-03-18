import streamlit as st
import requests

# 1. Page Config - Layout Corporativo
st.set_page_config(
    page_title="ERP Intelligence Copilot - YAITEC Edition",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Estilização visual (opcional) para manter um visual limpo e corporativo
st.markdown("""
<style>
    .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
    }
    .stChatFloatingInputContainer {
        padding-bottom: 1rem;
    }
</style>
""", unsafe_allow_html=True)

# 2. Sidebar - Menu Lateral (Simulando ERP)
with st.sidebar:
    st.title("🏢 YAITEC ERP")
    st.markdown("---")
    st.subheader("Módulos")
    
    # Painéis inativos para contexto visual
    st.button("📊 Dashboard Geral", use_container_width=True, disabled=True)
    st.button("💰 Vendas & Faturamento", use_container_width=True, disabled=True)
    st.button("📦 Controle de Estoque", use_container_width=True, disabled=True)
    st.button("👥 Gestão de Clientes", use_container_width=True, disabled=True)
    
    st.markdown("---")
    st.subheader("Ingestão de Ficheiros Segura (LGPD/GDPR)")
    
    uploaded_file = st.file_uploader("Envie Fatura ou Contrato (.txt)", type=["txt"])
    if uploaded_file is not None:
        if st.button("Processar Documento e Extrair Dados", use_container_width=True):
            with st.spinner("Anonimizando e extraindo com IA..."):
                try:
                    # Envia para a nossa API FastAPI local
                    files = {"file": (uploaded_file.name, uploaded_file.getvalue(), "text/plain")}
                    upload_response = requests.post("http://localhost:8000/api/upload-document", files=files, timeout=60)
                    
                    if upload_response.status_code == 200:
                        st.success("Documento protegido e processado!")
                        # Salva na session state para exibir no expander abaixo
                        st.session_state.doc_result = upload_response.json()
                    else:
                        st.error(f"Erro: {upload_response.text}")
                except Exception as e:
                    st.error(f"Erro de conexão com FastAPI: {str(e)}")
                    
    with st.expander("Ver Bastidores da Anonimização"):
        if "doc_result" in st.session_state:
            result = st.session_state.doc_result
            st.info(f"Entidades sensíveis protegidas: {result.get('sensitive_entities_found', 0)}")
            st.markdown("**Texto Mascarado enviado à Anthropic:**")
            st.code(result.get("anonymized_text_preview", ""), language="text")
            st.markdown("---")
            st.markdown("**Dados Retornados e Desanonimizados:**")
            
            # Formata JSON de string para objeto caso seja string
            extracted = result.get("extracted_data", {})
            import json
            if isinstance(extracted, str):
                try:
                    extracted = json.loads(extracted)
                except:
                    pass
            st.json(extracted)
        else:
            st.info("Envie um arquivo para testar a proteção LGPD em tempo real.")

    st.markdown("---")
    st.subheader("Copilot AI")
    # Botão funcional para limpar histórico
    if st.button("🗑️ Limpar Histórico de Conversa", use_container_width=True, type="primary"):
        st.session_state.messages = []
        st.rerun()

    st.markdown("---")
    st.caption("v1.0.0 - ERP Intelligence Copilot")


# Header principal da página
st.title("🤖 ERP Intelligence Copilot")
st.markdown("Assistente Virtual Corporativo. Faça perguntas sobre vendas, estoque e clientes.")
st.markdown("---")

# 3. Gerenciamento de Estado (Session State)
if "messages" not in st.session_state:
    st.session_state.messages = [
        {"role": "assistant", "content": "Olá! Sou o seu ERP Copilot. Como posso ajudar com a análise dos dados do negócio hoje?"}
    ]

# Renderizar o histórico de mensagens
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# 4 e 5. Interface de chat e integração com a API FastAPI
API_URL = "http://localhost:8000/api/chat"

if prompt := st.chat_input("Ex: Qual o produto mais vendido este mês?"):
    # Salvar a mensagem do usuário no estado e exibir na tela
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # Preparar a chamada à API e exibir o spinner
    with st.chat_message("assistant"):
        response_placeholder = st.empty()
        
        with st.spinner('Analisando dados do ERP...'):
            try:
                # 6. Fazendo a requisição POST para o backend
                payload = {"message": prompt}
                response = requests.post(API_URL, json=payload, timeout=30)
                
                # Tratar resposta bem-sucedida
                if response.status_code == 200:
                    data = response.json()
                    ai_reply = data.get("response", "Nenhuma resposta encontrada.")
                    
                    # Exibir e salvar a resposta
                    response_placeholder.markdown(ai_reply)
                    st.session_state.messages.append({"role": "assistant", "content": ai_reply})
                else:
                    # Tratar erro retornado pela API
                    error_msg = f"Erro da API: {response.status_code} - {response.text}"
                    st.error(error_msg)
                    st.session_state.messages.append({"role": "assistant", "content": f"Oops, encontrei um erro: {error_msg}"})
                    
            except requests.exceptions.ConnectionError:
                # 7. Tratamento de Exceções de UI (FastAPI offline)
                error_alert = "Falha de Conexão: O servidor de IA (FastAPI) parece estar offline. Por favor, verifique se o backend está rodando na porta 8000."
                st.error(error_alert, icon="🚨")
            except requests.exceptions.Timeout:
                st.error("Timeout: O servidor demorou muito para responder.", icon="⏱️")
            except Exception as e:
                st.error(f"Erro inesperado no cliente: {str(e)}")
