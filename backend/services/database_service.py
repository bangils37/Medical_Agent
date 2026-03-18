from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, func
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import os
from datetime import datetime

DATABASE_URL = "sqlite:///./medical_agent.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class Consultation(Base):
    """
    Model lưu trữ thông tin các cuộc tư vấn.
    """
    __tablename__ = "consultations"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String, index=True)
    query = Column(Text)
    response = Column(Text)
    intent_category = Column(String)
    urgency_level = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)

def init_db():
    Base.metadata.create_all(bind=engine)

def log_consultation(user_id: str, query: str, response: str, intent_data: dict):
    """
    Lưu vết cuộc tư vấn vào database.
    """
    db = SessionLocal()
    try:
        consultation = Consultation(
            user_id=user_id,
            query=query,
            response=response,
            intent_category=intent_data.get("category"),
            urgency_level=intent_data.get("urgency")
        )
        db.add(consultation)
        db.commit()
        db.refresh(consultation)
        return consultation.id
    except Exception as e:
        print(f"Error logging consultation: {e}")
        db.rollback()
    finally:
        db.close()

def get_history(user_id: str, limit: int = 10):
    """
    Lấy lịch sử tư vấn của người dùng.
    """
    db = SessionLocal()
    try:
        return db.query(Consultation).filter(Consultation.user_id == user_id).order_by(Consultation.created_at.desc()).limit(limit).all()
    finally:
        db.close()
