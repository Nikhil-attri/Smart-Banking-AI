"""Real-time banking chatbot with rich content, context, and knowledge base."""
import json
from datetime import datetime
from typing import Any, AsyncGenerator

from sqlalchemy.orm import Session

from app.data.banking_knowledge import FAQS, GREETINGS, PRODUCTS, SUGGESTIONS_DEFAULT
from app.ml.nlp_engine import resolve_intent, extract_entities, sentiment_analysis
from app.ml.chat_intent_model import get_custom_response_hint
from app.models.banking import Account, Transaction, Loan, FixedDeposit
from app.models.complaint import Complaint
from app.models.chat import ChatSession, ChatMessage
from app.models.user import User
from app.services.transaction_analyzer import analyze_spending
from app.ml.recommendation_engine import generate_recommendations, financial_health_score
from app.services.financial_advisor import calculate_emi


def _mask_account(num: str) -> str:
    return f"****{num[-4:]}" if len(num) >= 4 else num


def _build_cards(intent: str, data: dict) -> list[dict]:
    cards: list[dict] = []
    if intent == "balance" and "balance" in data:
        cards.append({"type": "balance", "title": "Available balance", "value": data["balance"], "subtitle": data.get("account_masked")})
    if "transactions" in data:
        cards.append({"type": "transactions", "title": "Recent activity", "items": data["transactions"][:5]})
    if "branches" in data:
        cards.append({"type": "branches", "title": "Near you", "items": data["branches"]})
    if "health" in data:
        cards.append({"type": "health", "title": "Financial health", "grade": data["health"].get("grade"), "score": data["health"].get("score")})
    return cards


def _faq_answer(message: str) -> str | None:
    t = message.lower()
    for key, answer in FAQS.items():
        keywords = key.replace("_", " ").split()
        if any(k in t for k in keywords) or key.replace("_", " ") in t:
            return answer
    if "upi" in t and "limit" in t:
        return FAQS["upi_limit"]
    if "block" in t and "card" in t:
        return FAQS["block_card"]
    return None


def _product_answer(message: str) -> tuple[str, dict] | None:
    t = message.lower()
    if any(w in t for w in ["home loan", "housing loan", "mortgage"]):
        p = PRODUCTS["home_loan"]
        return (
            f"**{p['name']}**\n"
            f"• Interest from {p['rate_from']}\n"
            f"• Tenure up to {p['max_tenure']}\n"
            f"• Max amount {p['max_amount']}\n"
            f"• {' • '.join(p['features'])}",
            {"product": "home_loan"},
        )
    if "credit card" in t or "card benefit" in t:
        p = PRODUCTS["credit_card"]
        return (
            f"**{p['name']}**\n"
            f"• Annual fee: {p['annual_fee']}\n"
            f"• Rewards: {p['rewards']}\n"
            f"• Credit limit: {p['limit_range']}",
            {"product": "credit_card"},
        )
    if "fd" in t or "fixed deposit" in t:
        p = PRODUCTS["fd"]
        rates = ", ".join(f"{k}: {v}" for k, v in p["rates"].items())
        return (
            f"**{p['name']}**\n"
            f"• Rates: {rates}\n"
            f"• Minimum: {p['min']}\n"
            f"• {' • '.join(p['features'])}",
            {"product": "fd"},
        )
    if "savings account" in t or "account type" in t:
        p = PRODUCTS["savings"]
        return (
            f"**{p['name']}**\n"
            f"• Interest: {p['rate']}\n"
            f"• Min balance: {p['min_balance']}\n"
            f"• {' • '.join(p['features'])}",
            {"product": "savings"},
        )
    return None


def _contextual_followup(last_intent: str | None) -> list[str]:
    followups = {
        "balance": ["Show mini statement", "Spending insights", "Transfer limits"],
        "statement": ["Categorize my spending", "Any duplicate payments?", "Download PDF statement"],
        "loan": ["Calculate EMI for ₹50 lakh", "Loan eligibility", "Prepayment options"],
        "fraud": ["Block my card", "Report unauthorized transaction", "Security tips"],
        "complaint": ["Track my complaint", "Speak to human agent", "Escalate issue"],
    }
    return followups.get(last_intent or "", SUGGESTIONS_DEFAULT[:3])


def generate_response(
    db: Session,
    user: User,
    message: str,
    language: str = "en",
    session_id: int | None = None,
) -> dict[str, Any]:
    intent, confidence, intent_source = resolve_intent(message)
    entities = extract_entities(message)
    sentiment = sentiment_analysis(message)
    t = message.lower().strip()

    # Load conversation context
    last_intent = None
    if session_id:
        prev = (
            db.query(ChatMessage)
            .filter(ChatMessage.session_id == session_id, ChatMessage.role == "assistant")
            .order_by(ChatMessage.created_at.desc())
            .first()
        )
        if prev and prev.intent:
            last_intent = prev.intent

    account = db.query(Account).filter(Account.user_id == user.id).first()
    data: dict[str, Any] = {"intent": intent, "confidence": confidence, "intent_source": intent_source, "entities": entities}
    response_parts: list[str] = []
    suggestions = _contextual_followup(intent if intent != "unknown" else last_intent)

    # Greetings
    if any(g in t for g in ["hello", "hi", "hey", "namaste", "good morning", "start"]):
        intent = "greeting"
        response_parts.append(GREETINGS.get(language, GREETINGS["en"]))
        response_parts.append("\n\nTry asking:\n• " + "\n• ".join(SUGGESTIONS_DEFAULT[:4]))
        suggestions = SUGGESTIONS_DEFAULT[:5]

    elif intent == "faq" or (intent == "unknown" and _faq_answer(message)):
        faq = _faq_answer(message)
        if faq:
            intent = "faq"
            response_parts.append(faq)
        else:
            prod = _product_answer(message)
            if prod:
                response_parts.append(prod[0])
                data.update(prod[1])
            else:
                response_parts.append(
                    "I can help with:\n"
                    "• **Accounts** — balance, statements, UPI/NEFT limits\n"
                    "• **Loans & FD** — EMI, rates, eligibility\n"
                    "• **Cards** — limits, block, rewards\n"
                    "• **Security** — fraud, phishing, block card\n"
                    "• **Service** — complaints, branches, KYC\n\n"
                    "What would you like to know?"
                )

    elif prod := _product_answer(message):
        response_parts.append(prod[0])
        data.update(prod[1])
        intent = "product_info"

    elif intent == "balance" and account:
        masked = _mask_account(account.account_number)
        data["balance"] = f"₹{account.balance:,.2f}"
        data["account_masked"] = masked
        response_parts.append(
            f"Your **available balance** is **₹{account.balance:,.2f}**.\n\n"
            f"Account: `{masked}` ({account.account_type.title()})\n"
            f"As of {datetime.utcnow().strftime('%d %b %Y, %I:%M %p UTC')}"
        )
        if account.balance < 10000:
            response_parts.append("\n\n💡 Tip: Enable auto-sweep to grow idle balance into FD.")

    elif intent == "statement" and account:
        txns = (
            db.query(Transaction)
            .filter(Transaction.account_id == account.id)
            .order_by(Transaction.created_at.desc())
            .limit(8)
            .all()
        )
        if not txns:
            response_parts.append("No recent transactions on this account.")
        else:
            lines = []
            for txn in txns:
                sign = "+" if txn.txn_type == "credit" else "−"
                lines.append(
                    f"| {txn.created_at.strftime('%d %b')} | {sign}₹{txn.amount:,.0f} | {txn.merchant or txn.category or '—'} |"
                )
            response_parts.append(
                "**Mini statement** (last 8)\n\n"
                "| Date | Amount | Details |\n|------|--------|--------|\n"
                + "\n".join(lines)
            )
            data["transactions"] = [
                {"date": t.created_at.strftime("%d %b"), "amount": t.amount, "type": t.txn_type, "merchant": t.merchant}
                for t in txns
            ]

    elif intent == "last_txn" and account:
        txn = db.query(Transaction).filter(Transaction.account_id == account.id).order_by(Transaction.created_at.desc()).first()
        if txn:
            response_parts.append(
                f"**Last transaction**\n"
                f"• Amount: ₹{txn.amount:,.2f} ({txn.txn_type})\n"
                f"• Merchant: {txn.merchant or 'N/A'}\n"
                f"• Category: {txn.category or 'uncategorized'}\n"
                f"• Date: {txn.created_at.strftime('%d %b %Y at %H:%M')}"
                + (f"\n• ⚠️ Fraud score: {txn.fraud_score:.2f}" if txn.is_flagged else "")
            )
        else:
            response_parts.append("No transactions found yet.")

    elif intent == "loan":
        loans = db.query(Loan).filter(Loan.user_id == user.id).all()
        if loans:
            for l in loans:
                response_parts.append(
                    f"**{l.loan_type}**\n"
                    f"• EMI: ₹{l.emi:,.0f}/month\n"
                    f"• Outstanding: ₹{l.outstanding:,.0f}\n"
                    f"• Tenure left: ~{l.tenure_months} months"
                )
            emi_demo = calculate_emi(5000000, 8.5, 240)
            response_parts.append(f"\n_Example: ₹50L new loan @ 8.5% → EMI ₹{emi_demo['emi']:,.0f}/mo_")
        else:
            response_parts.append(
                f"No active loans. **Home loan** from {PRODUCTS['home_loan']['rate_from']}. "
                "Ask *loan eligibility* for a personalized estimate."
            )

    elif intent == "fd_rd":
        fds = db.query(FixedDeposit).filter(FixedDeposit.user_id == user.id).all()
        if fds:
            for f in fds:
                response_parts.append(
                    f"**{f.fd_type}** — ₹{f.amount:,.0f} @ {f.rate}% → matures **{f.maturity_date.strftime('%d %b %Y')}**"
                )
        else:
            rates = PRODUCTS["fd"]["rates"]
            response_parts.append(
                "No active FD/RD.\n**Current FD rates:** "
                + ", ".join(f"{k} {v}" for k, v in rates.items())
                + f"\nMinimum deposit: {PRODUCTS['fd']['min']}"
            )

    elif intent == "credit_card":
        p = PRODUCTS["credit_card"]
        response_parts.append(
            f"**{p['name']}**\n"
            f"• {p['rewards']}\n"
            f"• Limit range: {p['limit_range']}\n"
            f"• {FAQS['block_card']}"
        )

    elif intent == "locator":
        branches = [
            {"name": "Main Street Branch", "distance_km": 0.8, "hours": "9 AM – 5 PM", "phone": "080-4000-1001"},
            {"name": "City Center ATM", "distance_km": 1.2, "hours": "24×7", "phone": "—"},
            {"name": "Tech Park Lounge", "distance_km": 2.4, "hours": "10 AM – 4 PM", "phone": "080-4000-1002"},
        ]
        data["branches"] = branches
        lines = [f"• **{b['name']}** — {b['distance_km']} km ({b['hours']})" for b in branches]
        response_parts.append("**Branches & ATMs near you**\n\n" + "\n".join(lines))

    elif intent == "complaint":
        open_c = db.query(Complaint).filter(Complaint.user_id == user.id, Complaint.status == "open").count()
        response_parts.append(
            "I'll help register your complaint.\n"
            f"You have **{open_c} open** complaint(s).\n\n"
            "Describe the issue here, or go to **Complaints** in the menu for full tracking with AI priority routing."
        )
        suggestions = ["Track complaint status", "Card not working", "Wrong debit on account"]

    elif intent == "track_complaint":
        complaints = db.query(Complaint).filter(Complaint.user_id == user.id).order_by(Complaint.created_at.desc()).limit(3).all()
        if complaints:
            for c in complaints:
                response_parts.append(
                    f"• **#{c.id}** {c.title} — _{c.status}_ ({c.urgency} priority, {c.department})"
                )
        else:
            response_parts.append("No complaints on file. Need to raise one?")

    elif intent == "fraud" or "block" in t and "card" in t:
        if "block" in t:
            response_parts.append(
                "🛑 **Card block requested**\n"
                "Your debit card ending **4567** is scheduled for temporary block (simulation).\n"
                "Confirm via OTP in the app, or call **1800-103-2024** immediately.\n\n"
                + FAQS["block_card"]
            )
        else:
            response_parts.append(
                "**Fraud assistance**\n"
                "1. Do **not** share OTP with anyone\n"
                "2. Say **block my card** to freeze debit card\n"
                "3. Review recent transactions in **Transactions**\n"
                "4. File a complaint — we escalate critical cases in **4 hours**\n\n"
                "Our AI monitors every payment with Random Forest + Isolation Forest models."
            )

    elif intent == "transfer":
        response_parts.append(
            "**Transfer options**\n"
            f"• UPI: {FAQS['upi_limit']}\n"
            f"• IMPS: {FAQS['imps']}\n"
            f"• NEFT: {FAQS['neft']}\n\n"
            "Use **QR Pay** in the app for instant merchant payments."
        )

    elif intent in ("recommendation", "unknown") and account and any(
        w in t for w in ["spend", "insight", "budget", "save", "analytics"]
    ):
        analysis = analyze_spending(db, account.id)
        health = financial_health_score(
            account.balance, 80000, analysis.get("total_spent", 30000), 0.15, 0.2
        )
        data["health"] = health
        recs = generate_recommendations(analysis["by_category"], account.balance)
        intent = "recommendation"
        cats = analysis.get("by_category", {})
        cat_lines = "\n".join(f"• {k.title()}: ₹{v:,.0f}" for k, v in sorted(cats.items(), key=lambda x: -x[1])[:5])
        response_parts.append(
            f"**Spending insights** (last {analysis.get('period_days', 30)} days)\n\n"
            f"Total spent: **₹{analysis.get('total_spent', 0):,.0f}** ({analysis.get('change_percent', 0):+.0f}% vs prior period)\n\n"
            f"{cat_lines}\n\n"
            f"**Financial health:** {health['grade']} ({health['score']}/100)\n\n"
            "**AI tips:**\n" + "\n".join(f"• {r['message']}" for r in recs[:4])
        )
        for ins in analysis.get("insights", []):
            response_parts.append(f"\n• {ins}")

    elif "emi" in t and entities.get("amount"):
        principal = float(entities["amount"])
        emi = calculate_emi(principal, 8.5, 240)
        response_parts.append(
            f"**EMI estimate** for ₹{principal:,.0f} @ 8.5% for 20 years:\n"
            f"• Monthly EMI: **₹{emi['emi']:,.0f}**\n"
            f"• Total interest: ₹{emi['total_interest']:,.0f}"
        )
        intent = "loan"

    else:
        response_parts.append(
            "I'm not sure I understood that. Here's what I'm great at:\n"
            "• Balance & statements\n"
            "• Loans, FD, credit cards\n"
            "• Branches & ATMs\n"
            "• Fraud & card block\n"
            "• Spending insights\n\n"
            "Pick a suggestion below or rephrase your question."
        )
        suggestions = SUGGESTIONS_DEFAULT

    custom_hint = get_custom_response_hint(intent)
    if custom_hint:
        response_parts.append(f"\n\n📌 _From your trained model:_ {custom_hint}")

    response_text = "\n\n".join(response_parts)

    if language == "hi" and intent not in ("greeting",):
        response_text += "\n\n_(हिंदी में पूर्ण अनुवाद जल्द उपलब्ध)_"
    elif language in ("ta", "te"):
        response_text += f"\n\n_({language.upper()} translation coming soon)_"

    cards = _build_cards(intent, data)

    return {
        "response": response_text,
        "intent": intent,
        "confidence": confidence,
        "sentiment": sentiment,
        "data": data,
        "cards": cards,
        "suggestions": suggestions[:5],
        "intent_source": intent_source,
    }


async def stream_tokens(text: str, chunk_size: int = 3) -> AsyncGenerator[str, None]:
    import asyncio

    words = text.split(" ")
    buffer: list[str] = []
    for i, word in enumerate(words):
        buffer.append(word)
        if len(buffer) >= chunk_size or i == len(words) - 1:
            yield " ".join(buffer) + (" " if i < len(words) - 1 else "")
            buffer = []
            await asyncio.sleep(0.04)


def persist_exchange(
    db: Session,
    user_id: int,
    user_message: str,
    assistant_payload: dict,
    session_id: int | None,
) -> int:
    if not session_id:
        session = ChatSession(user_id=user_id, title=user_message[:50])
        db.add(session)
        db.flush()
        session_id = session.id
    else:
        session = db.query(ChatSession).filter(ChatSession.id == session_id, ChatSession.user_id == user_id).first()
        if not session:
            session = ChatSession(user_id=user_id, title=user_message[:50])
            db.add(session)
            db.flush()
            session_id = session.id

    db.add(ChatMessage(session_id=session_id, role="user", content=user_message))
    db.add(
        ChatMessage(
            session_id=session_id,
            role="assistant",
            content=assistant_payload["response"],
            intent=assistant_payload.get("intent"),
            meta_json=json.dumps({"cards": assistant_payload.get("cards"), "suggestions": assistant_payload.get("suggestions")}),
        )
    )
    session.updated_at = datetime.utcnow()
    db.commit()
    return session_id
