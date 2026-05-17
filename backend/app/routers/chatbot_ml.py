import json
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.ml_training import ChatTrainingExample, ChatTrainingRun
from app.models.chat import ChatMessage
from app.security import require_roles, get_current_user
from app.models.user import User
from app.ml.chat_intent_model import (
    train_from_samples,
    get_model_status,
    predict_intent,
    parse_csv,
    parse_jsonl,
    load_artifacts,
)
from app.ml import nlp_engine
from app.ml.chat_intent_model import get_custom_response_hint

router = APIRouter(prefix="/api/ml/chatbot", tags=["Chatbot ML"])

admin = require_roles("admin")
DATA_DIR = Path(__file__).parent.parent.parent / "data" / "training"


class TrainingSample(BaseModel):
    text: str
    intent: str
    response: str | None = None


class BulkSamples(BaseModel):
    samples: list[TrainingSample]


class PredictRequest(BaseModel):
    text: str


def _examples_to_dict(rows: list[ChatTrainingExample]) -> list[dict[str, str]]:
    return [
        {"text": r.text, "intent": r.intent, "response": r.response or ""}
        for r in rows
        if r.active
    ]


@router.get("/status")
def status(user: User = Depends(admin)):
    return get_model_status()


@router.get("/dataset")
def list_dataset(
    intent: str | None = None,
    limit: int = Query(500, le=5000),
    user: User = Depends(admin),
    db: Session = Depends(get_db),
):
    q = db.query(ChatTrainingExample).filter(ChatTrainingExample.active == True)
    if intent:
        q = q.filter(ChatTrainingExample.intent == intent)
    rows = q.order_by(ChatTrainingExample.id.desc()).limit(limit).all()
    counts: dict[str, int] = {}
    for r in db.query(ChatTrainingExample).filter(ChatTrainingExample.active == True).all():
        counts[r.intent] = counts.get(r.intent, 0) + 1
    return {
        "total": len(rows),
        "intent_counts": counts,
        "samples": [
            {"id": r.id, "text": r.text, "intent": r.intent, "response": r.response, "source": r.source}
            for r in rows
        ],
    }


@router.post("/dataset")
def add_samples(data: BulkSamples, user: User = Depends(admin), db: Session = Depends(get_db)):
    if not data.samples:
        raise HTTPException(400, "No samples provided")
    for s in data.samples:
        db.add(
            ChatTrainingExample(
                text=s.text.strip(),
                intent=s.intent.strip().lower().replace(" ", "_"),
                response=s.response,
                source="api",
            )
        )
    db.commit()
    return {"added": len(data.samples)}


@router.delete("/dataset/{example_id}")
def delete_sample(example_id: int, user: User = Depends(admin), db: Session = Depends(get_db)):
    row = db.query(ChatTrainingExample).filter(ChatTrainingExample.id == example_id).first()
    if not row:
        raise HTTPException(404, "Not found")
    row.active = False
    db.commit()
    return {"deleted": example_id}


@router.post("/dataset/upload")
async def upload_dataset(
    file: UploadFile = File(...),
    user: User = Depends(admin),
    db: Session = Depends(get_db),
):
    content = (await file.read()).decode("utf-8", errors="replace")
    name = (file.filename or "").lower()
    if name.endswith(".jsonl") or name.endswith(".json"):
        rows = parse_jsonl(content) if name.endswith(".jsonl") else [
            {"text": x["text"], "intent": x["intent"], "response": x.get("response", "")}
            for x in json.loads(content)
            if isinstance(x, dict)
        ]
    elif name.endswith(".csv"):
        rows = parse_csv(content)
    else:
        raise HTTPException(400, "Upload .csv or .jsonl file")

    if not rows:
        raise HTTPException(400, "No valid rows found")

    for r in rows:
        db.add(
            ChatTrainingExample(
                text=r["text"],
                intent=r["intent"].lower().replace(" ", "_"),
                response=r.get("response") or None,
                source=f"upload:{file.filename}",
            )
        )
    db.commit()
    return {"imported": len(rows), "filename": file.filename}


@router.post("/dataset/seed-default")
def seed_default_dataset(user: User = Depends(admin), db: Session = Depends(get_db)):
    path = DATA_DIR / "chatbot_intents.csv"
    if not path.exists():
        raise HTTPException(404, "Default dataset file missing")
    rows = parse_csv(path.read_text(encoding="utf-8"))
    existing = db.query(ChatTrainingExample).count()
    if existing > 10:
        return {"message": "Dataset already has samples", "count": existing}
    for r in rows:
        db.add(
            ChatTrainingExample(
                text=r["text"],
                intent=r["intent"],
                response=r.get("response") or None,
                source="default_seed",
            )
        )
    db.commit()
    return {"imported": len(rows)}


@router.post("/train")
def train_model(
    use_db: bool = True,
    include_default_file: bool = True,
    user: User = Depends(admin),
    db: Session = Depends(get_db),
):
    samples: list[dict[str, str]] = []

    if use_db:
        samples.extend(_examples_to_dict(db.query(ChatTrainingExample).filter(ChatTrainingExample.active == True).all()))

    if include_default_file:
        path = DATA_DIR / "chatbot_intents.csv"
        if path.exists():
            file_rows = parse_csv(path.read_text(encoding="utf-8"))
            seen = {(s["text"].lower(), s["intent"]) for s in samples}
            for r in file_rows:
                key = (r["text"].lower(), r["intent"])
                if key not in seen:
                    samples.append(r)
                    seen.add(key)

    if len(samples) < 4:
        raise HTTPException(
            400,
            "Not enough training data. Run POST /dataset/seed-default or upload CSV first.",
        )

    run = ChatTrainingRun(samples_count=len(samples), status="running")
    db.add(run)
    db.commit()

    try:
        result = train_from_samples(samples)
        run.status = "completed"
        run.accuracy = result["accuracy"]
        run.f1_macro = result["f1_macro"]
        run.intents_json = json.dumps(result["intents"])
        db.commit()
        nlp_engine.reload_intent_model()
        return {"run_id": run.id, **result}
    except Exception as e:
        run.status = "failed"
        run.error_message = str(e)
        db.commit()
        raise HTTPException(500, str(e)) from e


@router.get("/runs")
def training_runs(user: User = Depends(admin), db: Session = Depends(get_db)):
    runs = db.query(ChatTrainingRun).order_by(ChatTrainingRun.id.desc()).limit(20).all()
    return [
        {
            "id": r.id,
            "samples": r.samples_count,
            "accuracy": r.accuracy,
            "f1": r.f1_macro,
            "status": r.status,
            "at": r.created_at.isoformat(),
            "error": r.error_message,
        }
        for r in runs
    ]


@router.post("/predict")
def predict(data: PredictRequest, user: User = Depends(admin)):
    ml_intent, ml_conf = predict_intent(data.text)
    rule_intent, rule_conf = nlp_engine.detect_intent_rules(data.text)
    final_intent, source = nlp_engine.resolve_intent(data.text)
    return {
        "text": data.text,
        "ml_intent": ml_intent,
        "ml_confidence": ml_conf,
        "rule_intent": rule_intent,
        "rule_confidence": rule_conf,
        "final_intent": final_intent,
        "source": source,
        "custom_hint": get_custom_response_hint(final_intent),
    }


@router.post("/export-from-chats")
def export_from_chats(
    limit: int = Query(200, le=2000),
    user: User = Depends(admin),
    db: Session = Depends(get_db),
):
    """Build training pairs from user messages + assistant intents (review before training)."""
    msgs = (
        db.query(ChatMessage)
        .filter(ChatMessage.role == "user")
        .order_by(ChatMessage.id.desc())
        .limit(limit)
        .all()
    )
    exported = []
    for m in msgs:
        reply = (
            db.query(ChatMessage)
            .filter(ChatMessage.session_id == m.session_id, ChatMessage.role == "assistant", ChatMessage.id > m.id)
            .order_by(ChatMessage.id)
            .first()
        )
        intent = reply.intent if reply and reply.intent else "unknown"
        if intent == "unknown":
            continue
        exported.append({"text": m.content, "intent": intent, "response": "", "source": "chat_export"})
    return {"exported": len(exported), "samples": exported[:50], "note": "POST these to /dataset then /train"}


@router.get("/template")
def download_template(user: User = Depends(admin)):
    return {
        "format": "CSV with columns: text,intent,response (response optional)",
        "example": {"text": "What is my balance", "intent": "balance", "response": "Optional custom line"},
        "intents_hint": sorted(nlp_engine.INTENTS.keys()),
    }
