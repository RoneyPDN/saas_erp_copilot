import logging
from app.database.database import SessionLocal, engine, Base
from app.models.domain import Cliente, Produto, Venda
from datetime import datetime, timedelta
import random

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def init_db():
    try:
        # Create all tables in the engine (creates erp_mock.db)
        logger.info("Criando tabelas no banco de dados...")
        Base.metadata.create_all(bind=engine)
        
        db = SessionLocal()
        # Check if database is empty by querying Cliente
        if db.query(Cliente).count() == 0:
            logger.info("Banco vazio. Populando com dados fictícios (10-20 linhas)...")
            populate_mock_data(db)
        else:
            logger.info("O banco de dados já possui registros.")
    except Exception as e:
        logger.error(f"Falha ao inicializar o banco de dados: {e}")
    finally:
        db.close()

def populate_mock_data(db):
    try:
        segmentos = ["Tecnologia", "Varejo", "Saúde", "Finanças", "Educação"]
        categorias = ["Eletrônicos", "Móveis", "Software", "Serviços", "Licenças"]

        # Populating Clientes
        clientes = []
        for i in range(1, 16):
            cliente = Cliente(
                nome=f"Empresa Cliente {i} LTDA",
                segmento=random.choice(segmentos),
                data_cadastro=datetime.utcnow() - timedelta(days=random.randint(10, 365))
            )
            clientes.append(cliente)
        
        db.add_all(clientes)
        db.commit()

        # Populating Produtos
        produtos = []
        for i in range(1, 11):
            produto = Produto(
                nome=f"Produto Corporativo {i}",
                categoria=random.choice(categorias),
                preco=round(random.uniform(500.0, 10000.0), 2),
                quantidade_estoque=random.randint(10, 200)
            )
            produtos.append(produto)

        db.add_all(produtos)
        db.commit()

        # Fetch inserted data to get their IDs
        db_clientes = db.query(Cliente).all()
        db_produtos = db.query(Produto).all()

        # Populating Vendas
        vendas = []
        for _ in range(20):
            cliente = random.choice(db_clientes)
            produto = random.choice(db_produtos)
            qtd = random.randint(1, 5)
            venda = Venda(
                cliente_id=cliente.id,
                produto_id=produto.id,
                quantidade=qtd,
                valor_total=qtd * produto.preco,
                data_venda=datetime.utcnow() - timedelta(days=random.randint(1, 30))
            )
            vendas.append(venda)
        
        db.add_all(vendas)
        db.commit()
        logger.info("Dados fictícios inseridos com sucesso.")
    except Exception as e:
        db.rollback()
        logger.error(f"Erro ao inserir dados fictícios: {e}")
