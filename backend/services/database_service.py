from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, func
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import os
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

DATABASE_URL = "sqlite:///./medical_agent.db"

# Tăng giới hạn pool và timeout để xử lý quá tải (Vấp ngã 2)
engine = create_engine(
    DATABASE_URL, 
    connect_args={"check_same_thread": False},
    pool_size=20,
    max_overflow=10,
    pool_timeout=30
)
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
    Sửa lỗi (Vấp ngã 2): Đảm bảo đóng session ngay cả khi có lỗi xảy ra.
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
        logger.info(f"Logged consultation {consultation.id}")
        return consultation.id
    except Exception as e:
        logger.error(f"Error logging consultation: {e}")
        db.rollback()
    finally:
        db.close() # Quan trọng để tránh leak connection

def get_history(user_id: str, limit: int = 10):
    """
    Lấy lịch sử tư vấn của người dùng.
    """
    db = SessionLocal()
    try:
        return db.query(Consultation).filter(Consultation.user_id == user_id).order_by(Consultation.created_at.desc()).limit(limit).all()
    finally:
        db.close()
