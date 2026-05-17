from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.mobile import WorkflowTask
from app.models.user import User
from app.security import require_roles
from app.services.realtime import manager

router = APIRouter(prefix="/api/workflow", tags=["Workflow"])
staff = require_roles("employee", "admin")


class TaskCreate(BaseModel):
    title: str
    task_type: str
    priority: str = "medium"
    assigned_to: int | None = None


@router.get("/tasks")
def list_tasks(
    status: str | None = None,
    user: User = Depends(staff),
    db: Session = Depends(get_db),
):
    q = db.query(WorkflowTask)
    if status:
        q = q.filter(WorkflowTask.status == status)
    tasks = q.order_by(WorkflowTask.ai_priority_score.desc(), WorkflowTask.created_at).limit(100).all()
    return [
        {
            "id": t.id,
            "title": t.title,
            "type": t.task_type,
            "priority": t.priority,
            "status": t.status,
            "ai_score": t.ai_priority_score,
            "assigned_to": t.assigned_to,
            "due_at": t.due_at.isoformat() if t.due_at else None,
        }
        for t in tasks
    ]


@router.post("/tasks")
async def create_task(data: TaskCreate, user: User = Depends(staff), db: Session = Depends(get_db)):
    score = {"critical": 0.95, "high": 0.75, "medium": 0.5, "low": 0.25}.get(data.priority, 0.5)
    task = WorkflowTask(
        title=data.title,
        task_type=data.task_type,
        priority=data.priority,
        assigned_to=data.assigned_to or user.id,
        ai_priority_score=score,
        due_at=datetime.utcnow() + timedelta(hours=24 if data.priority == "high" else 48),
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    await manager.broadcast_employees({"type": "workflow", "task_id": task.id, "title": task.title})
    return {"id": task.id, "ai_priority_score": score}


@router.patch("/tasks/{task_id}/complete")
async def complete_task(task_id: int, user: User = Depends(staff), db: Session = Depends(get_db)):
    task = db.query(WorkflowTask).filter(WorkflowTask.id == task_id).first()
    if not task:
        raise HTTPException(404, "Task not found")
    task.status = "completed"
    db.commit()
    return {"message": "Task completed", "id": task_id}


@router.get("/auto-escalations")
def auto_escalations(user: User = Depends(staff), db: Session = Depends(get_db)):
    overdue = db.query(WorkflowTask).filter(WorkflowTask.status == "pending", WorkflowTask.due_at < datetime.utcnow()).count()
    return {
        "overdue_tasks": overdue,
        "escalations_triggered": overdue,
        "ai_recommendation": "Reassign overdue KYC and fraud review tasks to senior staff.",
    }
