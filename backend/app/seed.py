"""Seed demo users and banking data."""
from datetime import datetime, timedelta
import random

from app.database import SessionLocal, engine, Base
from app.models.user import User
from app.models.banking import Account, Transaction, Loan, FixedDeposit
from app.models.mobile import Notification, WorkflowTask
from app.security import hash_password
from app.services.transaction_analyzer import categorize_transaction
from app.ml.fraud_detector import train_models

MERCHANTS = [
    ("Swiggy", "food", 450),
    ("Indian Oil", "fuel", 2500),
    ("Amazon", "shopping", 3200),
    ("Netflix", "subscription", 649),
    ("Salary Credit", "transfer", 75000),
]


def seed_extras(db):
    customer = db.query(User).filter(User.email == "customer@bank.demo").first()
    employee = db.query(User).filter(User.email == "employee@bank.demo").first()
    if customer and not db.query(Notification).filter(Notification.user_id == customer.id).first():
        for title, body, cat in [
            ("Welcome to SmartBank AI", "Your account is protected by real-time fraud AI.", "general"),
            ("Spending insight", "Shopping spend is 20% higher than last month.", "analytics"),
            ("Security tip", "Enable biometric login for faster secure access.", "security"),
        ]:
            db.add(Notification(user_id=customer.id, title=title, body=body, category=cat))
    if employee and not db.query(WorkflowTask).first():
        db.add(WorkflowTask(title="Review flagged UPI transaction", task_type="fraud_review", assigned_to=employee.id, priority="high", ai_priority_score=0.85, due_at=datetime.utcnow() + timedelta(hours=8)))
        db.add(WorkflowTask(title="KYC document batch approval", task_type="kyc", assigned_to=employee.id, priority="medium", ai_priority_score=0.55, due_at=datetime.utcnow() + timedelta(hours=24)))
    db.commit()


def seed():
    Base.metadata.create_all(bind=engine)
    train_models()
    db = SessionLocal()
    if db.query(User).filter(User.email == "customer@bank.demo").first():
        seed_extras(db)
        print("Extras seeded (notifications, workflow)")
        db.close()
        return

    users = [
        User(email="customer@bank.demo", phone="9876543210", hashed_password=hash_password("demo123"), full_name="Demo Customer", role="customer", email_verified=True, phone_verified=True, biometric_enabled=True, face_id_hash="demo_face_token_12345678"),
        User(email="employee@bank.demo", phone="9876543211", hashed_password=hash_password("demo123"), full_name="Demo Employee", role="employee", email_verified=True, phone_verified=True, branch_id="BR001"),
        User(email="admin@bank.demo", phone="9876543212", hashed_password=hash_password("demo123"), full_name="Demo Admin", role="admin", email_verified=True, phone_verified=True),
    ]
    for u in users:
        db.add(u)
    db.commit()

    customer = db.query(User).filter(User.email == "customer@bank.demo").first()
    acc = Account(user_id=customer.id, account_number="ACC1000123456", account_type="savings", balance=125000.0)
    db.add(acc)
    db.commit()

    for i in range(25):
        merchant, cat_hint, base = random.choice(MERCHANTS)
        amt = base * random.uniform(0.5, 1.5)
        txn_type = "credit" if "Salary" in merchant else "debit"
        t = Transaction(
            account_id=acc.id,
            amount=round(amt, 2),
            txn_type=txn_type,
            category=cat_hint,
            merchant=merchant,
            description=f"Payment to {merchant}",
            created_at=datetime.utcnow() - timedelta(days=random.randint(0, 28)),
        )
        db.add(t)

    db.add(Loan(user_id=customer.id, loan_type="Home Loan", principal=2500000, emi=28500, tenure_months=240, outstanding=2100000))
    db.add(FixedDeposit(user_id=customer.id, fd_type="FD", amount=100000, rate=7.1, maturity_date=datetime.utcnow() + timedelta(days=365)))
    db.commit()
    seed_extras(db)
    db.close()
    print("Seed complete. Login: customer@bank.demo / demo123")


if __name__ == "__main__":
    seed()
