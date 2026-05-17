"""NLP: intent detection, entity extraction, sentiment."""
import re
from typing import Any

INTENTS = {
    "greeting": [r"^hello", r"^hi\b", r"^hey", r"namaste", r"good morning", r"good evening"],
    "balance": [r"balance", r"how much", r"account balance", r"शेष", r"बैलेंस"],
    "statement": [r"statement", r"mini statement", r"transactions", r"विवरण"],
    "last_txn": [r"last transaction", r"recent payment", r"अंतिम"],
    "loan": [r"loan", r"emi", r"ऋण"],
    "fd_rd": [r"fixed deposit", r"\bfd\b", r"\brd\b", r"recurring"],
    "credit_card": [r"credit card", r"card limit", r"बिल"],
    "locator": [r"atm", r"branch", r"nearest", r"locator"],
    "complaint": [r"complaint", r"issue", r"problem", r"शिकायत"],
    "track_complaint": [r"track complaint", r"ticket status", r"शिकायत स्थिति"],
    "faq": [r"what is", r"how to", r"help", r"सहायता"],
    "fraud": [r"fraud", r"unauthorized", r"suspicious", r"धोखाधड़ी"],
    "transfer": [r"transfer", r"send money", r"pay"],
    "recommendation": [r"suggest", r"recommend", r"save more", r"investment", r"spending", r"insight", r"budget"],
    "product_info": [r"interest rate", r"product", r"benefits", r"features", r"eligibility"],
}

ENTITIES = {
    "amount": r"(?:₹|rs\.?|inr)\s*([\d,]+(?:\.\d+)?)",
    "account": r"account\s*(?:no\.?|number)?\s*(\d+)",
}


ML_CONFIDENCE_THRESHOLD = 0.42
RULE_CONFIDENCE_THRESHOLD = 0.35


def detect_intent_rules(text: str) -> tuple[str, float]:
    text_lower = text.lower().strip()
    best_intent, best_score = "unknown", 0.0
    for intent, patterns in INTENTS.items():
        matches = sum(1 for p in patterns if re.search(p, text_lower, re.I))
        score = matches / max(len(patterns), 1)
        if score > best_score:
            best_score, best_intent = score, intent
    confidence = min(0.95, 0.4 + best_score * 0.55) if best_intent != "unknown" else 0.2
    return best_intent, round(confidence, 3)


def detect_intent_ml(text: str) -> tuple[str, float]:
    from app.ml.chat_intent_model import predict_intent

    return predict_intent(text)


def resolve_intent(text: str) -> tuple[str, float, str]:
    """Pick intent from trained ML model or rule fallback. Returns (intent, confidence, source)."""
    ml_intent, ml_conf = detect_intent_ml(text)
    if ml_intent != "unknown" and ml_conf >= ML_CONFIDENCE_THRESHOLD:
        return ml_intent, ml_conf, "ml"

    rule_intent, rule_conf = detect_intent_rules(text)
    if rule_intent != "unknown" and rule_conf >= RULE_CONFIDENCE_THRESHOLD:
        return rule_intent, rule_conf, "rules"

    if ml_intent != "unknown" and ml_conf > rule_conf:
        return ml_intent, ml_conf, "ml"
    return rule_intent, rule_conf, "rules"


def detect_intent(text: str) -> tuple[str, float]:
    intent, confidence, _ = resolve_intent(text)
    return intent, confidence


def reload_intent_model() -> None:
    from app.ml.chat_intent_model import load_artifacts

    load_artifacts(force=True)


def extract_entities(text: str) -> dict[str, Any]:
    entities: dict[str, Any] = {}
    for name, pattern in ENTITIES.items():
        m = re.search(pattern, text, re.I)
        if m:
            val = m.group(1).replace(",", "")
            entities[name] = float(val) if name == "amount" else val
    return entities


def sentiment_analysis(text: str) -> dict:
    negative = ["angry", "terrible", "worst", "fraud", "cheat", "गुस्सा", "खराब"]
    positive = ["thank", "great", "good", "excellent", "धन्यवाद", "अच्छा"]
    t = text.lower()
    neg = sum(1 for w in negative if w in t)
    pos = sum(1 for w in positive if w in t)
    if neg > pos:
        label, score = "negative", -0.3 - 0.2 * neg
    elif pos > neg:
        label, score = "positive", 0.3 + 0.2 * pos
    else:
        label, score = "neutral", 0.0
    return {"label": label, "score": round(max(-1, min(1, score)), 3)}


def classify_complaint(text: str) -> dict:
    categories = {
        "card": [r"card", r"atm", r"debit", r"credit"],
        "transaction": [r"payment", r"transfer", r"deducted", r"wrong amount"],
        "loan": [r"loan", r"emi"],
        "account": [r"account", r"kyc", r"login"],
        "service": [r"branch", r"staff", r"wait"],
    }
    text_l = text.lower()
    scores = {cat: sum(1 for p in pats if re.search(p, text_l)) for cat, pats in categories.items()}
    category = max(scores, key=scores.get) if max(scores.values()) > 0 else "general"
    sentiment = sentiment_analysis(text)
    urgency = "high" if sentiment["label"] == "negative" and sentiment["score"] < -0.5 else "medium"
    if any(w in text_l for w in ["urgent", "immediately", "fraud", "stolen"]):
        urgency = "critical"
    dept_map = {
        "card": "card_services",
        "transaction": "operations",
        "loan": "loans",
        "account": "account_services",
        "service": "branch_ops",
        "general": "customer_care",
    }
    return {
        "category": category,
        "department": dept_map[category],
        "urgency": urgency,
        "sentiment": sentiment,
    }
