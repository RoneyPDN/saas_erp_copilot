# SaaS ERP Copilot

> MVP de copiloto corporativo que consulta dados fictícios em SQLite por tool calling e demonstra anonimização de documentos antes do envio a um LLM.

## Visão geral

O projeto combina FastAPI, SQLAlchemy/SQLite, Streamlit e Anthropic. O modelo pode propor uma consulta SQL; a aplicação a executa em uma conexão SQLite aberta em modo somente leitura e devolve o resultado para a resposta final. Um fluxo separado recebe `.txt`, anonimiza entidades com Microsoft Presidio, solicita extração estruturada ao modelo e restaura os valores localmente.

## Capacidades verificadas

- modelos `Cliente`, `Produto` e `Venda` com SQLAlchemy;
- seed de dados fictícios na inicialização;
- perguntas sobre clientes, estoque, produtos e vendas;
- tool calling com SQLite `mode=ro`;
- novas tentativas quando o SQL falha;
- upload `.txt`, anonimização e desanonimização com Presidio;
- NLP português configurado para `pt_core_news_lg`;
- interface Streamlit para chat e documentos.

## Arquitetura

```mermaid
flowchart LR
    UI["Streamlit"] --> API["FastAPI"]
    API --> AG["AI SQL Agent"]
    AG --> LLM["Anthropic API"]
    LLM -->|tool_use| RO["SQLite read-only"]
    RO --> DB[("erp_mock.db")]
    API --> DOC["Upload .txt"]
    DOC --> PII["Presidio"]
    PII --> LLM
```

## Stack

| Área | Tecnologias |
| --- | --- |
| API | FastAPI, Pydantic, Uvicorn |
| Dados | SQLite, SQLAlchemy |
| IA | Anthropic SDK e tool calling |
| Privacidade | Presidio e spaCy |
| UI | Streamlit e Requests |

## Como executar

Pré-requisitos: Python 3.10+, chave Anthropic e modelo spaCy `pt_core_news_lg`.

```bash
git clone https://github.com/RoneyPDN/saas_erp_copilot.git
cd saas_erp_copilot
python -m venv .venv
python -m pip install -r requirements.txt
python -m spacy download pt_core_news_lg
```

Crie `.env` local:

```env
ANTHROPIC_API_KEY=sua_chave_local
```

Em terminais separados:

```bash
python -m uvicorn app.main:app --reload --port 8000
python -m streamlit run app_frontend.py
```

- health: `http://localhost:8000/api/health`
- OpenAPI: `http://localhost:8000/docs`
- Streamlit: normalmente `http://localhost:8501`

## API

| Método | Rota | Descrição |
| --- | --- | --- |
| `GET` | `/api/health` | estado básico da API |
| `GET` | `/api/teste-db` | cinco clientes recentes |
| `POST` | `/api/chat` | pergunta ao agente SQL |
| `POST` | `/api/upload-document` | processa documento `.txt` |

## Segurança e privacidade

O executor abre o banco com `mode=ro`, reduzindo o risco de escrita pela tool. Ainda assim, o SQL é produzido pelo modelo; um produto real deveria adicionar parser/allowlist, limites de execução e autorização por linha.

No fluxo documental, apenas o texto anonimizado é enviado ao provedor. Esta é uma demonstração técnica e não uma certificação de conformidade LGPD/GDPR.

## Limitações

- Dados locais são aleatórios e fictícios.
- Requer Anthropic e pode gerar custo.
- CORS está como `*`, apenas adequado ao desenvolvimento.
- Não há autenticação, RBAC, multi-tenancy ou auditoria.
- Não há telemetria de tokens, custo, latência ou avaliações.
- O upload não define limite explícito de tamanho.
- O modelo NLP grande é carregado na importação do serviço.
- Não foram encontrados testes, migrations ou configuração de deploy.
- Módulos desabilitados na sidebar são contexto visual, não ERP implementado.

## Próximas evoluções

- autenticação e isolamento por tenant;
- validação de SQL e timeout de query;
- migrations e seed determinístico;
- limites de arquivo e política de retenção;
- LLMOps com traces, custos e avaliações;
- testes com Anthropic mockado e CORS por ambiente.

## Status

MVP local de portfólio. Não há afirmação de deploy público, segurança de produção ou conformidade certificada.

