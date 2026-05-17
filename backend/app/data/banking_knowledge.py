"""Banking knowledge base for rich chatbot answers."""

PRODUCTS = {
    "savings": {
        "name": "Smart Savings Account",
        "rate": "3.5% p.a.",
        "min_balance": "₹0 (zero balance available)",
        "features": ["Free UPI", "Virtual debit card", "AI spending insights", "24/7 chat support"],
    },
    "fd": {
        "name": "Fixed Deposit",
        "rates": {"1y": "7.1%", "2y": "7.25%", "3y": "7.4%"},
        "min": "₹10,000",
        "features": ["Premature withdrawal with penalty", "Loan against FD up to 90%"],
    },
    "home_loan": {
        "name": "Home Loan",
        "rate_from": "8.35% p.a.",
        "max_tenure": "30 years",
        "max_amount": "₹5 Cr",
        "features": ["Balance transfer", "Top-up facility", "Tax benefits under 80C/24B"],
    },
    "credit_card": {
        "name": "Platinum Rewards Card",
        "annual_fee": "₹2,999 (waived first year)",
        "rewards": "2% on dining, 1% on all spends",
        "limit_range": "₹50,000 – ₹10,00,000",
    },
}

FAQS = {
    "upi_limit": "UPI daily limit is ₹1,00,000 per account. Per transaction max ₹1,00,000 for verified merchants.",
    "imps": "IMPS is available 24×7. Charges: ₹5 per transfer up to ₹1L. Settlement is instant.",
    "neft": "NEFT batches run every 30 minutes on working days. No charges for savings account holders.",
    "kyc": "Complete KYC via Aadhaar OTP in the app, or visit any branch with PAN + address proof.",
    "block_card": "Say 'block my card' here or use Cards → Block in the app. Hotline: 1800-103-2024 (24×7).",
    "cheque": "Cheque books dispatch in 5–7 working days. Stop payment via app or branch.",
    "interest_savings": "Interest on savings is calculated on daily balance, credited quarterly.",
    "nominee": "Add/update nominee under Profile → Nominee. Requires OTP verification.",
}

GREETINGS = {
    "en": "Hello! I'm **Aria**, your SmartBank AI assistant. I can check balances, explain products, track spending, and help with fraud or complaints — in real time.",
    "hi": "नमस्ते! मैं **Aria** हूँ, आपकी SmartBank AI सहायक। बैलेंस, लोन, FD, शिकायत और सुरक्षा में मदद कर सकती हूँ।",
    "ta": "வணக்கம்! நான் **Aria**, உங்கள் SmartBank AI உதவியாளர்.",
    "te": "నమస్కారం! నేను **Aria**, మీ SmartBank AI సహాయకురాలు.",
}

SUGGESTIONS_DEFAULT = [
    "What is my balance?",
    "Show last 5 transactions",
    "Explain home loan rates",
    "How do I block my card?",
    "Spending insights this month",
]
