from fastapi import APIRouter, File, UploadFile, HTTPException
import logging
from app.services.privacy_service import privacy_service
from app.services.ai_engine import get_anthropic_client

router = APIRouter()
logger = logging.getLogger(__name__)

PARSE_SYSTEM_PROMPT = """Você é um especialista em processamento de documentos corporativos de um ERP.
Seu trabalho é receber o texto de uma fatura ou contrato anonimizado e extrair as informações principais em um formato JSON estritamente estruturado.
Retorne APENAS um JSON válido. Não inclua Markdown como ```json ou texto explicativo antes ou depois.

Esquema JSON esperado:
{
  "tipo_documento": "fatura|contrato|outro",
  "partes_envolvidas": ["Lista de nomes, empresas ou placeholders encontrados (ex: <PERSON_1>)"],
  "valores": ["Lista de valores monetarios encontrados no documento"],
  "emails_contato": ["Lista de emails encontrados"],
  "resumo": "Um breve resumo do documento"
}
"""

@router.post("/upload-document", tags=["Document Ingestion"])
async def upload_document(file: UploadFile = File(...)):
    """
    Recebe um arquivo .txt (fatura/contrato), anonimiza dados sensíveis usando o Presidio,
    envia ao Claude para extração de dados estruturados e desanonimiza a resposta.
    """
    if not file.filename.endswith('.txt'):
        raise HTTPException(status_code=400, detail="Apenas arquivos .txt são suportados nesta versão MVP.")
        
    try:
        content_bytes = await file.read()
        text = content_bytes.decode('utf-8')
        
        logger.info(f"Processando arquivo: {file.filename}")
        
        # 1. Anonimizar o texto
        anonymized_text, mapping = privacy_service.anonymize_text(text)
        logger.info(f"Texto anonimizado. Foram encontrados {len(mapping)} dados sensíveis.")
        
        # 2. Enviar texto anonimizado para a LLM (Claude)
        try:
            client = get_anthropic_client()
            response = client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=1000,
                system=PARSE_SYSTEM_PROMPT,
                messages=[
                    {"role": "user", "content": f"Extraia os dados deste documento:\n\n{anonymized_text}"}
                ]
            )
            
            # Obter resposta JSON (anonimizada)
            llm_response = next((block.text for block in response.content if block.type == "text"), "")
        except Exception as llm_err:
            logger.error(f"Erro na API da Anthropic: {str(llm_err)}")
            raise HTTPException(status_code=502, detail=f"Falha na comunicação com a IA: {str(llm_err)}")
            
        # 3. Desanonimizar o JSON retornando os dados reais
        deanonymized_json = privacy_service.deanonymize_text(llm_response, mapping)
        
        return {
            "status": "success",
            "filename": file.filename,
            "anonymized_text_preview": anonymized_text,
            "extracted_data": deanonymized_json,
            "sensitive_entities_found": len(mapping)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erro ao processar documento: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Erro interno ao processar documento.")
