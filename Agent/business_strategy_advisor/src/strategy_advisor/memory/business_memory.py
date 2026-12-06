"""Persistent business memory (Advisor SQLite, isolated by business).

Stores durable, non-ERP facts/statements/decisions. ERP metrics are NOT stored
here (retrieved live as evidence). Each record keeps source + confidence.
"""

from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from sqlalchemy import Column, DateTime, Float, Integer, String, Text

from ..persistence.database import get_session_factory
from ..persistence.models import Base


class BusinessMemoryRecord(Base):
    __tablename__ = "business_memory"
    id = Column(Integer, primary_key=True, autoincrement=True)
    business_id = Column(String(128), nullable=False, index=True)
    user_id = Column(String(128), nullable=True)
    category = Column(String(64), nullable=False)  # profile/goal/constraint/preference/decision/diagnosis
    content = Column(Text, nullable=False)
    source = Column(String(32), nullable=False, default="user")  # user | ai_hypothesis | system
    confidence = Column(Float, default=0.5)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class BusinessMemoryRepository:
    def add(self, business_id: str, category: str, content: str,
            source: str = "user", confidence: float = 0.5, user_id: Optional[str] = None) -> int:
        session = get_session_factory()()
        try:
            rec = BusinessMemoryRecord(business_id=business_id, user_id=user_id, category=category,
                                       content=content, source=source, confidence=confidence)
            session.add(rec)
            session.commit()
            return rec.id
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def list(self, business_id: str, category: Optional[str] = None, limit: int = 20) -> List[dict]:
        session = get_session_factory()()
        try:
            q = session.query(BusinessMemoryRecord).filter_by(business_id=business_id)
            if category:
                q = q.filter_by(category=category)
            rows = q.order_by(BusinessMemoryRecord.updated_at.desc()).limit(limit).all()
            return [{"id": r.id, "category": r.category, "content": r.content,
                     "source": r.source, "confidence": r.confidence} for r in rows]
        finally:
            session.close()

    def delete(self, business_id: str, memory_id: int) -> bool:
        session = get_session_factory()()
        try:
            rec = session.get(BusinessMemoryRecord, memory_id)
            if rec is None or rec.business_id != business_id:
                return False
            session.delete(rec)
            session.commit()
            return True
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()