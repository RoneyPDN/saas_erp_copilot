import logging
import re
from presidio_analyzer import AnalyzerEngine, RecognizerRegistry
from presidio_analyzer.nlp_engine import NlpEngineProvider
from presidio_anonymizer import AnonymizerEngine
from presidio_anonymizer.entities import OperatorConfig

logger = logging.getLogger(__name__)

class PrivacyService:
    def __init__(self):
        self.logger = logger
        self.logger.info("Inicializando PrivacyService com suporte LGPD (pt_core_news_lg)...")
        
        # Configuracao do NLP engine para usar o spacy pt_core_news_lg
        configuration = {
            "nlp_engine_name": "spacy",
            "models": [{"lang_code": "pt", "model_name": "pt_core_news_lg"}],
        }
        
        # Providers
        provider = NlpEngineProvider(nlp_configuration=configuration)
        nlp_engine = provider.create_engine()
        
        # Analyzer & Anonymizer
        registry = RecognizerRegistry()
        registry.load_predefined_recognizers(nlp_engine=nlp_engine, languages=["pt"])
        
        self.analyzer = AnalyzerEngine(nlp_engine=nlp_engine, registry=registry, supported_languages=["pt"])
        self.anonymizer = AnonymizerEngine()
        self.logger.info("PrivacyService inicializado com sucesso.")

    def anonymize_text(self, text: str) -> tuple[str, dict]:
        """
        Recebe um texto original, identifica entidades (PERSON, PHONE_NUMBER, EMAIL_ADDRESS, etc.) 
        e substitui por placeholders unicos.
        Retorna:
          - Texto mascarado
          - Dicionario mapeando cada placeholder pro valor original
        """
        if not text:
            return "", {}
            
        # Analisa entidades no texto em portugues
        results = self.analyzer.analyze(text=text, language="pt")
        
        # Precisamos de placeholders unicos. O Presidio padrao usa <ENTITY_TYPE> igual pra todos de um tipo.
        # Faremos manualmente para conseguir o mapping.
        
        mapping = {}
        anonymized_text = text
        
        # Ordenamos do ultimo pro primeiro para nao quebrar os indices (positions) durante a substituicao
        sorted_results = sorted(results, key=lambda x: x.start, reverse=True)
        
        # Para garantir que tipos iguais (ex: duas PERSON, Joazinho e Maria) tenham placeholders unicos 
        # (ex: <PERSON_1>, <PERSON_2>)
        counter = {}
        
        for res in sorted_results:
            entity_type = res.entity_type
            
            # Se for uma entidade ignorada ou mto baixa pontuacao (opcional: threshold)
            if res.score < 0.4:
                continue
                
            original_value = text[res.start:res.end]
            
            # Mapeia pra nao substituir o mesmo valor 2 vezes com placeholders diferentes desnecessariamente, mas
            # pelo simples replace position, apenas incrementamos o counter
            if entity_type not in counter:
                counter[entity_type] = 1
            else:
                counter[entity_type] += 1
                
            placeholder = f"<{entity_type}_{counter[entity_type]}>"
            
            mapping[placeholder] = original_value
            
            # Substitui no texto usando os indices
            anonymized_text = anonymized_text[:res.start] + placeholder + anonymized_text[res.end:]
            
        return anonymized_text, mapping

    def deanonymize_text(self, text_or_json: str, mapping: dict) -> str:
        """
        Recebe texto estruturado e usa o dicionario para restaurar os dados originais.
        """
        if not text_or_json or not mapping:
            return text_or_json
            
        result = text_or_json
        # Substitui cada placeholder com o valor original
        for placeholder, original_value in mapping.items():
            result = result.replace(placeholder, original_value)
            
        return result

# Instancia Singleton do servico
privacy_service = PrivacyService()
