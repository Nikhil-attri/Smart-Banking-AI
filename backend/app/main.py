from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import engine, Base
from app.routers import auth, customer, complaints, employee, admin, mobile, security_ai, advanced, workflow, realtime, chat, chatbot_ml
from app.ml.fraud_detector import train_models
from app.ml.chat_intent_model import load_artifacts, get_model_status


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    train_models()
    load_artifacts()
    yield


app = FastAPI(
    title=settings.app_name,
    description="AI-Powered Smart Banking Ecosystem — Customer, Employee, Admin, ML & Security",
    version="1.0.0",
    lifespan=lifespan,
)

origins = [o.strip() for o in settings.cors_origins.split(",")]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(customer.router)
app.include_router(complaints.router)
app.include_router(employee.router)
app.include_router(admin.router)
app.include_router(mobile.router)
app.include_router(security_ai.router)
app.include_router(advanced.router)
app.include_router(workflow.router)
app.include_router(realtime.router)
app.include_router(chat.router)
app.include_router(chatbot_ml.router)


@app.get("/")
def root():
    return {
        "name": settings.app_name,
        "docs": "/docs",
        "modules": [
            "Customer AI Assistant",
            "Employee AI Dashboard",
            "Fraud Detection (RF + Isolation Forest)",
            "Smart Form Guidance",
            "Complaint Automation",
            "Financial Analytics",
            "Recommendation Engine",
            "Voice + Multilingual AI",
            "Security & Monitoring",
            "QR Payments & Push Notifications",
            "Phishing / Scam SMS Detection",
            "Computer Vision (Form / Face / Signature)",
            "Financial Advisor AI",
            "Blockchain Verification",
            "Workflow Automation",
            "WebSocket Real-time Alerts",
        ],
    }


@app.get("/health")
def health():
    return {"status": "ok"}
