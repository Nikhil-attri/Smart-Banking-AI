"""Computer vision stubs: form fields, face match, signature, document scan."""
import hashlib
import re
from typing import Any

KNOWN_FORMS = {
    "account_opening": ["full_name", "pan", "aadhaar", "address", "signature", "photo"],
    "loan_application": ["income", "employment", "loan_amount", "purpose", "signature"],
    "kyc_update": ["aadhaar", "address_proof", "photo"],
}


def detect_form(image_hint: str | None = None) -> dict:
    """Simulates form detection from camera frame metadata or filename."""
    hint = (image_hint or "account_opening").lower()
    form_type = "account_opening"
    for name in KNOWN_FORMS:
        if name in hint:
            form_type = name
            break
    fields = KNOWN_FORMS[form_type]
    return {
        "form_type": form_type,
        "confidence": 0.92,
        "fields_detected": [
            {"name": f, "bbox": [10 + i * 5, 20 + i * 8, 80, 12], "filled": i % 3 != 0}
            for i, f in enumerate(fields)
        ],
        "missing_fields": [f for i, f in enumerate(fields) if i % 3 == 0],
    }


def verify_face(stored_hash: str | None, capture_token: str) -> dict:
    cap_hash = hashlib.sha256(capture_token.encode()).hexdigest()[:32]
    if not stored_hash:
        return {"match": False, "score": 0.0, "message": "No enrolled face profile"}
    match = stored_hash[:16] == cap_hash[:16] or stored_hash == capture_token[:32]
    return {"match": match, "score": 0.97 if match else 0.12, "message": "Verified" if match else "Face mismatch"}


def verify_signature(reference_id: str, sample_data: str) -> dict:
    """Stub signature comparison."""
    sim = 0.85 + (len(sample_data) % 10) / 100
    mismatch = "scribble" in sample_data.lower()
    return {
        "match": not mismatch and sim > 0.8,
        "similarity": round(0.3 if mismatch else sim, 3),
        "alert": "signature_mismatch" if mismatch else None,
    }


def scan_document(text_content: str) -> dict:
    pan = re.search(r"[A-Z]{5}[0-9]{4}[A-Z]", text_content.upper())
    aadhaar = re.search(r"\b\d{4}\s?\d{4}\s?\d{4}\b", text_content)
    return {
        "document_type": "pan_card" if pan else "aadhaar" if aadhaar else "unknown",
        "extracted": {
            "pan": pan.group(0) if pan else None,
            "aadhaar": aadhaar.group(0).replace(" ", "") if aadhaar else None,
        },
        "quality_score": 0.88,
        "duplicate_risk": False,
    }
