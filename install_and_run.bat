@echo off
echo =======================================================
echo SaaS AI ERP Copilot - Backend Foundation Setup
echo =======================================================

echo [1/3] Instalando dependencias...
pip install -r requirements.txt

echo.
echo [2/3] Instalando modelo de linguagem PT-BR para Anonimizacao (LGPD)...
python -m spacy download pt_core_news_lg --quiet

echo.
echo [3/3] Iniciando o servidor FastAPI...
echo Pressione CTRL+C para parar o servidor.
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
