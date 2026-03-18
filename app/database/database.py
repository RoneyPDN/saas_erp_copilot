from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.exc import SQLAlchemyError
import logging

SQLALCHEMY_DATABASE_URL = "sqlite:///./erp_mock.db"
# Usado para SQLite no FastAPI para permitir múltiplas threads request
engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

# Dependência do FastAPI para injetar a sessão (conexão) em cada request
def get_db():
    db = SessionLocal()
    try:
        yield db
    except SQLAlchemyError as e:
        logging.error(f"Erro no banco de dados: {e}")
        db.rollback()
        raise
    finally:
        db.close()
