# database.py — SQLite with SQLAlchemy
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Text, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime

DATABASE_URL = "sqlite:///./linkedin_optimizer.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class User(Base):
    __tablename__ = "users"
    id               = Column(Integer, primary_key=True, index=True)
    name             = Column(String(100), nullable=False)
    email            = Column(String(150), unique=True, index=True, nullable=False)
    hashed_password  = Column(String(200), nullable=True)   # null for OAuth users
    linkedin_id      = Column(String(100), nullable=True)
    linkedin_token   = Column(String(500), nullable=True)
    avatar_url       = Column(String(300), nullable=True)
    is_oauth         = Column(Boolean, default=False)
    # stored profile fields (auto-filled from LinkedIn or manual)
    headline         = Column(Text, nullable=True)
    summary          = Column(Text, nullable=True)
    skills           = Column(Text, nullable=True)
    target_role      = Column(Text, nullable=True)
    industry         = Column(String(80), nullable=True)
    last_score       = Column(Float, default=0)
    created_at       = Column(DateTime, default=datetime.utcnow)
    last_login       = Column(DateTime, default=datetime.utcnow)


class AnalysisHistory(Base):
    __tablename__ = "analysis_history"
    id            = Column(Integer, primary_key=True, index=True)
    user_id       = Column(Integer, nullable=False)
    score         = Column(Float)
    result_json   = Column(Text)   # full JSON blob
    created_at    = Column(DateTime, default=datetime.utcnow)


def create_tables():
    Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
