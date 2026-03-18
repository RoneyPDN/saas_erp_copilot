from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import logging
from app.services.ai_engine import process_chat_message

router = APIRouter()
logger = logging.getLogger(__name__)

class ChatRequest(BaseModel):
    message: str

class ChatResponse(BaseModel):
    response: str

@router.post("/chat", response_model=ChatResponse, tags=["AI Agents"])
async def chat_endpoint(request: ChatRequest):
    """
    Recebe a mensagem em linguagem natural do usuário, e envia para o AI SQL Agent orquestrar.
    """
    try:
        logger.info(f"Nova mensagem de Chat recebida: {request.message}")
        
        # Chama o engine síncrono da AI de forma simples (para a base, bloqueante, mas funcional)
        ai_response = process_chat_message(request.message)
        
        return ChatResponse(response=ai_response)
    
    except ValueError as ve:
        # Erro de configuração (ex: falta variável de ambiente)
        logger.error(f"Erro de Validação/Configuração AI: {str(ve)}")
        raise HTTPException(status_code=500, detail=str(ve))
    except Exception as e:
        logger.error(f"Erro inesperado no servidor de AI: {str(e)}")
        raise HTTPException(
            status_code=500, 
            detail="O servidor processou a mensagem, mas encontrou um erro no orquestrador da IA."
        )
