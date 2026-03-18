from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database.database import get_db
from app.models.domain import Cliente
import logging

router = APIRouter()

@router.get("/health", tags=["System"])
def health_check():
    """
    Verifica a saúde da API.
    """
    return {"status": "ok", "message": "API do SaaS AI ERP Copilot está online e saudável."}

@router.get("/teste-db", tags=["System"])
def get_test_db(db: Session = Depends(get_db)):
    """
    Testa a conexão com o banco de dados retornando os 5 últimos clientes cadastrados.
    Trata exceções para evitar que a API caia em caso de falha no banco.
    """
    try:
        # Pega os últimos 5 clientes cadastrados (ordenados por ID descrescente)
        clientes = db.query(Cliente).order_by(Cliente.id.desc()).limit(5).all()
        return {"status": "success", "ultimos_clientes": clientes}
    except Exception as e:
        logging.error(f"Erro ao acessar banco de dados no /teste-db: {str(e)}")
        raise HTTPException(
            status_code=500, 
            detail="Erro interno de conexão com o banco de dados. Tente novamente mais tarde."
        )
