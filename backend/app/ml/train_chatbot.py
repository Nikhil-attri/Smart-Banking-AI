"""
Train chatbot intent model from your data file.

Usage:
  python -m app.ml.train_chatbot
  python -m app.ml.train_chatbot --csv path/to/my_data.csv
  python -m app.ml.train_chatbot --merge-db
"""
import argparse
from pathlib import Path

from app.database import SessionLocal, engine, Base
from app.models.ml_training import ChatTrainingExample
from app.ml.chat_intent_model import parse_csv, train_from_samples, get_model_status
from app.ml import nlp_engine


DEFAULT_CSV = Path(__file__).parent.parent.parent / "data" / "training" / "chatbot_intents.csv"


def main():
    parser = argparse.ArgumentParser(description="Train banking chatbot intent ML model")
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV, help="CSV: text,intent[,response]")
    parser.add_argument("--merge-db", action="store_true", help="Include samples from database")
    args = parser.parse_args()

    samples = parse_csv(args.csv.read_text(encoding="utf-8"))
    print(f"Loaded {len(samples)} rows from {args.csv}")

    if args.merge_db:
        Base.metadata.create_all(bind=engine)
        db = SessionLocal()
        rows = db.query(ChatTrainingExample).filter(ChatTrainingExample.active == True).all()
        seen = {(s["text"].lower(), s["intent"]) for s in samples}
        for r in rows:
            key = (r.text.lower(), r.intent)
            if key not in seen:
                samples.append({"text": r.text, "intent": r.intent, "response": r.response or ""})
                seen.add(key)
        db.close()
        print(f"Total after DB merge: {len(samples)}")

    result = train_from_samples(samples)
    nlp_engine.reload_intent_model()
    print("Training complete:")
    print(f"  Accuracy: {result['accuracy']}")
    print(f"  F1 macro: {result['f1_macro']}")
    print(f"  Intents: {', '.join(result['intents'])}")
    print(get_model_status())


if __name__ == "__main__":
    main()
