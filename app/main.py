from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from app.database.mock_data import init_db
from app.routers import system, chat, upload
from dotenv import load_dotenv

# Carrega as variáveis de ambiente do .env para o sistema
load_dotenv()

# Configurar eventos de startup e shutdown para inicializar o banco
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Inicializa banco de dados e injeta dados ficticios se estiver vazio
    init_db()
    yield
    # Lógica de shutdown (se houvesse) iria aqui

app = FastAPI(
    title="SaaS AI ERP Copilot - API Backend",
    description="Base da API do portfolio (FastAPI + SQLite)",
    version="1.0.0",
    lifespan=lifespan
)

# Configuração de CORS (Cross-Origin Resource Sharing)
# Permite que frontends rodem em outras portas consigam comunicar com esta API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Atenção: Em produção substitua por origens específicas
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Registra as rotas
app.include_router(system.router, prefix="/api")
app.include_router(chat.router, prefix="/api")
app.include_router(upload.router, prefix="/api")

if __name__ == "__main__":
    import uvicorn
    # Inicia o servidor local para desenvolvimento
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
