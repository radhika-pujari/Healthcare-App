from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# ✅ IN-MEMORY DB – no file on disk, no corruption
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

print("Using IN-MEMORY SQLite database:", SQLALCHEMY_DATABASE_URL)

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()
