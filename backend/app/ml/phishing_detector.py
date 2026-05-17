"""Scam SMS and phishing link detection."""
import re
from urllib.parse import urlparse

SUSPICIOUS_TLDS = {".xyz", ".top", ".click", ".loan", ".win", ".bid"}
URGENCY_PHRASES = [
    r"urgent",
    r"immediately",
    r"account.?blocked",
    r"verify.?now",
    r"click.?here",
    r"otp.?share",
    r"won.?prize",
    r"kyc.?expire",
    r"suspended",
]
BANK_IMPERSONATION = [r"sbi", r"hdfc", r"icici", r"axis", r"paytm", r"upi.?refund"]


def analyze_url(url: str) -> dict:
    score = 0.0
    flags: list[str] = []
    try:
        parsed = urlparse(url if "://" in url else f"https://{url}")
        host = (parsed.netloc or parsed.path).lower()
    except Exception:
        return {"risk_score": 0.9, "is_phishing": True, "flags": ["invalid_url"]}

    if re.search(r"\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}", host):
        score += 0.35
        flags.append("ip_address_host")
    if len(host) > 40:
        score += 0.15
        flags.append("long_domain")
    for tld in SUSPICIOUS_TLDS:
        if host.endswith(tld):
            score += 0.25
            flags.append(f"suspicious_tld{tld}")
    if host.count("-") >= 3:
        score += 0.15
        flags.append("hyphen_stuffing")
    if "login" in parsed.path.lower() or "verify" in parsed.path.lower():
        score += 0.1
        flags.append("credential_path")

    score = min(score, 1.0)
    return {
        "url": url,
        "risk_score": round(score, 3),
        "is_phishing": score >= 0.45,
        "action": "block" if score >= 0.7 else "warn" if score >= 0.45 else "allow",
        "flags": flags,
    }


def analyze_sms(text: str) -> dict:
    t = text.lower()
    score = 0.0
    flags: list[str] = []

    for p in URGENCY_PHRASES:
        if re.search(p, t):
            score += 0.12
            flags.append(f"urgency:{p}")

    for p in BANK_IMPERSONATION:
        if re.search(p, t):
            score += 0.08

    urls = re.findall(r"https?://\S+|www\.\S+", text, re.I)
    for u in urls:
        url_result = analyze_url(u)
        score = max(score, url_result["risk_score"])
        if url_result["flags"]:
            flags.extend(url_result["flags"])

    if re.search(r"share.{0,20}otp|send.{0,20}otp|reply.{0,20}otp", t):
        score += 0.35
        flags.append("otp_harvesting")

    score = min(score, 1.0)
    return {
        "risk_score": round(score, 3),
        "is_scam": score >= 0.4,
        "action": "block" if score >= 0.65 else "warn" if score >= 0.4 else "allow",
        "flags": list(set(flags))[:12],
        "urls_found": urls,
    }
