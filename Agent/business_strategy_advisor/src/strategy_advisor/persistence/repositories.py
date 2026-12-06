"""Repositories for business plans and tracking."""

from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from .database import get_session_factory
from .models import ActionProgressRecord, BusinessPlanRecord, FirecrawlSettingRecord, KpiObservationRecord, ResearchSessionRecord, ConversationRecord, ChatMessageRecord
from ..domain import BusinessPlan


class BusinessPlanRepository:
    def save(self, plan: BusinessPlan) -> None:
        session = get_session_factory()()
        try:
            rec = session.get(BusinessPlanRecord, plan.plan_id)
            if rec is None:
                rec = BusinessPlanRecord(plan_id=plan.plan_id, business_id=plan.business_id)
                session.add(rec)
            rec.business_id = plan.business_id
            rec.version = plan.version
            rec.status = plan.status.value
            rec.objective = plan.objective
            rec.plan_json = plan.model_dump(mode="json")
            rec.updated_at = datetime.utcnow()
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def get(self, plan_id: str) -> Optional[BusinessPlan]:
        session = get_session_factory()()
        try:
            rec = session.get(BusinessPlanRecord, plan_id)
            if rec is None:
                return None
            return BusinessPlan.model_validate(rec.plan_json)
        finally:
            session.close()

    def list_for_business(self, business_id: str) -> List[BusinessPlan]:
        session = get_session_factory()()
        try:
            rows = session.query(BusinessPlanRecord).filter_by(business_id=business_id).order_by(BusinessPlanRecord.created_at.desc()).all()
            return [BusinessPlan.model_validate(r.plan_json) for r in rows]
        finally:
            session.close()

    def update_status(self, plan_id: str, status: str, approved_by: Optional[str] = None) -> bool:
        session = get_session_factory()()
        try:
            rec = session.get(BusinessPlanRecord, plan_id)
            if rec is None:
                return False
            rec.status = status
            if approved_by:
                rec.approved_by = approved_by
                rec.approved_at = datetime.utcnow()
            # keep the plan body in sync with the new status
            try:
                plan_json = dict(rec.plan_json or {})
                plan_json["status"] = status
                if approved_by:
                    plan_json["approved_by"] = approved_by
                    plan_json["approved_at"] = datetime.utcnow().isoformat()
                rec.plan_json = plan_json
            except Exception:  # noqa: BLE001
                pass
            rec.updated_at = datetime.utcnow()
            session.commit()
            return True
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def get_status(self, plan_id: str) -> Optional[str]:
        session = get_session_factory()()
        try:
            rec = session.get(BusinessPlanRecord, plan_id)
            return rec.status if rec else None
        finally:
            session.close()

    def list_progress(self, plan_id: str) -> List[dict]:
        session = get_session_factory()()
        try:
            rows = session.query(ActionProgressRecord).filter_by(plan_id=plan_id).order_by(ActionProgressRecord.updated_at.desc()).all()
            return [
                {"action_id": r.action_id, "status": r.status, "progress_pct": r.progress_pct,
                 "notes": r.notes, "updated_at": r.updated_at.isoformat() if r.updated_at else None}
                for r in rows
            ]
        finally:
            session.close()

    def list_kpi_observations(self, plan_id: str) -> List[dict]:
        session = get_session_factory()()
        try:
            rows = session.query(KpiObservationRecord).filter_by(plan_id=plan_id).order_by(KpiObservationRecord.observed_at.desc()).all()
            return [
                {"kpi_name": r.kpi_name, "value": r.value, "notes": r.notes,
                 "observed_at": r.observed_at.isoformat() if r.observed_at else None}
                for r in rows
            ]
        finally:
            session.close()

    def history(self, plan_id: str) -> dict:
        session = get_session_factory()()
        try:
            rec = session.get(BusinessPlanRecord, plan_id)
            if rec is None:
                return {}
            return {
                "plan_id": plan_id,
                "status": rec.status,
                "approved_by": rec.approved_by,
                "approved_at": rec.approved_at.isoformat() if rec.approved_at else None,
                "created_at": rec.created_at.isoformat() if rec.created_at else None,
                "updated_at": rec.updated_at.isoformat() if rec.updated_at else None,
            }
        finally:
            session.close()

    def record_progress(self, plan_id: str, action_id: str, status: str, progress_pct: float = 0.0, notes: str = "") -> None:
        session = get_session_factory()()
        try:
            rec = ActionProgressRecord(plan_id=plan_id, action_id=action_id, status=status, progress_pct=progress_pct, notes=notes)
            session.add(rec)
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def record_kpi(self, plan_id: str, kpi_name: str, value: float, notes: str = "") -> None:
        session = get_session_factory()()
        try:
            rec = KpiObservationRecord(plan_id=plan_id, kpi_name=kpi_name, value=value, notes=notes)
            session.add(rec)
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()


class FirecrawlSettingRepository:
    def get(self, business_id: str) -> bool:
        from ..core.config import get_settings
        session = get_session_factory()()
        try:
            rec = session.get(FirecrawlSettingRecord, business_id)
            if rec is None:
                # default: enabled if configured
                return bool(get_settings().allow_live_providers)
            return bool(rec.enabled)
        finally:
            session.close()

    def set(self, business_id: str, enabled: bool, updated_by: str = "owner") -> bool:
        session = get_session_factory()()
        try:
            rec = session.get(FirecrawlSettingRecord, business_id)
            if rec is None:
                rec = FirecrawlSettingRecord(business_id=business_id, enabled=1 if enabled else 0, updated_by=updated_by)
                session.add(rec)
            else:
                rec.enabled = 1 if enabled else 0
                rec.updated_by = updated_by
            session.commit()
            return True
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()


class ConversationRepository:
    """Conversation + message persistence, isolated by business/user."""

    def create(self, conversation_id: str, business_id: str, user_id: Optional[str] = None, title: Optional[str] = None) -> None:
        session = get_session_factory()()
        try:
            rec = ConversationRecord(conversation_id=conversation_id, business_id=business_id,
                                     user_id=user_id, title=title or "New conversation")
            session.add(rec)
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def exists(self, conversation_id: str, business_id: str) -> bool:
        session = get_session_factory()()
        try:
            rec = session.get(ConversationRecord, conversation_id)
            return rec is not None and rec.business_id == business_id
        finally:
            session.close()

    def append(self, conversation_id: str, business_id: str, role: str, content: str,
               intent: Optional[str] = None, executed_tools: Optional[list] = None,
               evidence_refs: Optional[list] = None, related_plan_id: Optional[str] = None,
               action_status: Optional[str] = None, clarification_required: bool = False) -> None:
        session = get_session_factory()()
        try:
            session.add(ChatMessageRecord(
                conversation_id=conversation_id, business_id=business_id, role=role, content=content,
                intent=intent, executed_tools=executed_tools, evidence_refs=evidence_refs,
                related_plan_id=related_plan_id, action_status=action_status,
                clarification_required=1 if clarification_required else 0,
            ))
            conv = session.get(ConversationRecord, conversation_id)
            if conv:
                conv.updated_at = datetime.utcnow()
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def list_messages(self, conversation_id: str, business_id: str, limit: int = 50) -> List[dict]:
        session = get_session_factory()()
        try:
            rows = (session.query(ChatMessageRecord)
                    .filter_by(conversation_id=conversation_id, business_id=business_id)
                    .order_by(ChatMessageRecord.created_at.asc(), ChatMessageRecord.id.asc())
                    .limit(limit).all())
            return [
                {"role": r.role, "content": r.content, "intent": r.intent,
                 "executed_tools": r.executed_tools, "evidence_refs": r.evidence_refs,
                 "related_plan_id": r.related_plan_id, "action_status": r.action_status,
                 "clarification_required": bool(r.clarification_required)}
                for r in rows
            ]
        finally:
            session.close()

    def list_conversations(self, business_id: str) -> List[dict]:
        session = get_session_factory()()
        try:
            rows = (session.query(ConversationRecord)
                    .filter_by(business_id=business_id)
                    .order_by(ConversationRecord.updated_at.desc()).all())
            return [
                {"conversation_id": r.conversation_id, "title": r.title,
                 "created_at": r.created_at.isoformat() if r.created_at else None,
                 "updated_at": r.updated_at.isoformat() if r.updated_at else None}
                for r in rows
            ]
        finally:
            session.close()

    def delete(self, conversation_id: str, business_id: str) -> bool:
        session = get_session_factory()()
        try:
            conv = session.get(ConversationRecord, conversation_id)
            if conv is None or conv.business_id != business_id:
                return False
            session.query(ChatMessageRecord).filter_by(conversation_id=conversation_id, business_id=business_id).delete()
            session.delete(conv)
            session.commit()
            return True
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def rename(self, conversation_id: str, business_id: str, title: str) -> bool:
        session = get_session_factory()()
        try:
            conv = session.get(ConversationRecord, conversation_id)
            if conv is None or conv.business_id != business_id:
                return False
            conv.title = title
            conv.updated_at = datetime.utcnow()
            session.commit()
            return True
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()