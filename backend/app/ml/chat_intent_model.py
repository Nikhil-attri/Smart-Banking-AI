"""
Trainable chatbot intent classifier (TF-IDF + Logistic Regression).

Train on your own CSV/JSONL or via Admin API. Artifacts saved under ml/artifacts/chatbot/.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, f1_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

ARTIFACT_DIR = Path(__file__).parent / "artifacts" / "chatbot"
ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)

PIPELINE_PATH = ARTIFACT_DIR / "intent_pipeline.joblib"
META_PATH = ARTIFACT_DIR / "intent_meta.json"
RESPONSES_PATH = ARTIFACT_DIR / "intent_responses.json"

MIN_SAMPLES_PER_INTENT = 2
DEFAULT_TEST_SIZE = 0.2

_pipeline: Pipeline | None = None
_meta: dict[str, Any] | None = None
_responses: dict[str, list[str]] | None = None


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def load_artifacts(force: bool = False) -> bool:
    global _pipeline, _meta, _responses
    if _pipeline is not None and not force:
        return True
    if not PIPELINE_PATH.exists():
        _pipeline, _meta, _responses = None, None, {}
        return False
    _pipeline = joblib.load(PIPELINE_PATH)
    _meta = json.loads(META_PATH.read_text(encoding="utf-8")) if META_PATH.exists() else {}
    _responses = (
        json.loads(RESPONSES_PATH.read_text(encoding="utf-8")) if RESPONSES_PATH.exists() else {}
    )
    return True


def get_model_status() -> dict[str, Any]:
    load_artifacts()
    if not _meta:
        return {
            "trained": False,
            "message": "No custom model yet. Upload data and train, or use default seed dataset.",
            "artifact_dir": str(ARTIFACT_DIR),
        }
    return {
        "trained": True,
        "trained_at": _meta.get("trained_at"),
        "samples": _meta.get("samples"),
        "intents": _meta.get("intents", []),
        "accuracy": _meta.get("accuracy"),
        "f1_macro": _meta.get("f1_macro"),
        "version": _meta.get("version", 1),
        "custom_responses": sum(len(v) for v in (_responses or {}).values()),
    }


def predict_intent(text: str) -> tuple[str, float]:
    """Returns (intent, confidence). Falls back to unknown if model not loaded."""
    if not load_artifacts() or _pipeline is None:
        return "unknown", 0.0
    proba = _pipeline.predict_proba([text])[0]
    classes = list(_pipeline.named_steps["clf"].classes_)
    idx = int(np.argmax(proba))
    return classes[idx], round(float(proba[idx]), 4)


def get_custom_response_hint(intent: str) -> str | None:
    """Optional extra line from your training data responses."""
    load_artifacts()
    if not _responses or intent not in _responses:
        return None
    lines = _responses[intent]
    return lines[0] if lines else None


def train_from_samples(
    samples: list[dict[str, str]],
    test_size: float = DEFAULT_TEST_SIZE,
    random_state: int = 42,
) -> dict[str, Any]:
    """
    samples: [{"text": "...", "intent": "balance", "response": "optional"}]
    """
    global _pipeline, _meta, _responses

    if len(samples) < 4:
        raise ValueError("Need at least 4 training samples")

    texts = [s["text"].strip() for s in samples]
    labels = [s["intent"].strip().lower().replace(" ", "_") for s in samples]

    intent_counts: dict[str, int] = {}
    for lab in labels:
        intent_counts[lab] = intent_counts.get(lab, 0) + 1
    for intent, count in intent_counts.items():
        if count < MIN_SAMPLES_PER_INTENT:
            raise ValueError(f"Intent '{intent}' needs at least {MIN_SAMPLES_PER_INTENT} examples (has {count})")

    # Custom response templates per intent
    responses_map: dict[str, list[str]] = {}
    for s in samples:
        intent = s["intent"].strip().lower().replace(" ", "_")
        resp = (s.get("response") or "").strip()
        if resp:
            responses_map.setdefault(intent, [])
            if resp not in responses_map[intent]:
                responses_map[intent].append(resp)

    try:
        X_train, X_test, y_train, y_test = train_test_split(
            texts, labels, test_size=test_size, random_state=random_state, stratify=labels,
        )
    except ValueError:
        X_train, X_test, y_train, y_test = train_test_split(
            texts, labels, test_size=test_size, random_state=random_state,
        )

    pipeline = Pipeline([
        ("tfidf", TfidfVectorizer(ngram_range=(1, 2), max_features=15000, sublinear_tf=True)),
        ("clf", LogisticRegression(max_iter=2000, class_weight="balanced", C=1.0)),
    ])
    pipeline.fit(X_train, y_train)

    y_pred = pipeline.predict(X_test)
    accuracy = float(accuracy_score(y_test, y_pred))
    f1 = float(f1_score(y_test, y_pred, average="macro", zero_division=0))
    report = classification_report(y_test, y_pred, zero_division=0, output_dict=True)

    joblib.dump(pipeline, PIPELINE_PATH)
    meta = {
        "trained_at": _utc_now(),
        "samples": len(samples),
        "train_size": len(X_train),
        "test_size": len(X_test),
        "intents": sorted(intent_counts.keys()),
        "intent_counts": intent_counts,
        "accuracy": round(accuracy, 4),
        "f1_macro": round(f1, 4),
        "report": report,
        "version": (_meta or {}).get("version", 0) + 1 if _meta else 1,
    }
    META_PATH.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    RESPONSES_PATH.write_text(json.dumps(responses_map, indent=2), encoding="utf-8")

    _pipeline = pipeline
    _meta = meta
    _responses = responses_map

    return {
        "success": True,
        "accuracy": meta["accuracy"],
        "f1_macro": meta["f1_macro"],
        "intents": meta["intents"],
        "samples": meta["samples"],
        "trained_at": meta["trained_at"],
        "per_intent": report,
    }


def parse_csv(content: str) -> list[dict[str, str]]:
    import csv
    import io

    rows: list[dict[str, str]] = []
    reader = csv.DictReader(io.StringIO(content))
    if not reader.fieldnames:
        raise ValueError("CSV must have headers: text,intent[,response]")
    for row in reader:
        text = (row.get("text") or row.get("message") or row.get("utterance") or "").strip()
        intent = (row.get("intent") or row.get("label") or "").strip()
        if text and intent:
            rows.append({
                "text": text,
                "intent": intent,
                "response": (row.get("response") or row.get("answer") or "").strip(),
            })
    return rows


def parse_jsonl(content: str) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for line in content.splitlines():
        line = line.strip()
        if not line:
            continue
        obj = json.loads(line)
        text = (obj.get("text") or obj.get("message") or "").strip()
        intent = (obj.get("intent") or obj.get("label") or "").strip()
        if text and intent:
            rows.append({
                "text": text,
                "intent": intent,
                "response": (obj.get("response") or obj.get("answer") or "").strip(),
            })
    return rows
