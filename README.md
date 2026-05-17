# AI-Powered Smart Banking Ecosystem

Full-stack banking platform with **Customer AI Assistant**, **Employee AI Dashboard**, **Admin Console**, **Fraud ML**, **NLP Chatbot**, **Complaint Automation**, **Form Guidance**, **Voice Banking**, and **Security Monitoring**.

## Architecture

```
Customer Web App  →  API Gateway (FastAPI)  →  Fraud ML | NLP | Recommendations | Complaints
                                              ↓
                                         SQLite DB
                                              ↓
                    Employee Dashboard  +  Admin Panel
```

## Quick start

### Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate   # Windows
pip install -r requirements.txt
python -m app.seed
uvicorn app.main:app --reload --port 8000
```

API docs: http://localhost:8000/docs

### Frontend

```bash
cd frontend
npm install
npm run dev
```

App: http://localhost:5173

### Docker

```bash
docker compose up --build
```

## Demo accounts

| Role     | Email                 | Password |
|----------|-----------------------|----------|
| Customer | customer@bank.demo    | demo123  |
| Employee | employee@bank.demo    | demo123  |
| Admin    | admin@bank.demo       | demo123  |

## Feature map

### Customer
- Auth: JWT, OTP, biometric stubs, device risk scoring
- AI chatbot: balance, statements, loans, locator, complaints
- Transaction analyzer: categories, insights, budget
- Complaints: NLP classification, routing, tickets
- Form guidance, voice banking, accessibility modes

### Employee
- Dashboard, complaint/ticket management, AI reply suggestions
- Fraud monitor (RF + Isolation Forest scores)
- KYC assist, ticket analytics

### Admin
- User/role management, AI model status, audit & security logs
- System health analytics

### Trainable chatbot ML (your data)

**Model:** TF-IDF + Logistic Regression (scikit-learn) — intent classification you can retrain anytime.

**Training file format** (`backend/data/training/chatbot_intents.csv` or your own):

```csv
text,intent,response
What is my balance,balance,
Block my card,fraud,Optional custom hint shown in chat
```

**CLI (fastest):**

```bash
cd backend
.\.venv\Scripts\activate
python -m app.ml.train_chatbot
python -m app.ml.train_chatbot --csv C:\path\to\my_phrases.csv
python -m app.ml.train_chatbot --merge-db
```

**Admin API** (login as `admin@bank.demo`):

| Action | Endpoint |
|--------|----------|
| Status | `GET /api/ml/chatbot/status` |
| List data | `GET /api/ml/chatbot/dataset` |
| Add examples | `POST /api/ml/chatbot/dataset` |
| Upload CSV | `POST /api/ml/chatbot/dataset/upload` |
| Seed defaults | `POST /api/ml/chatbot/dataset/seed-default` |
| **Train** | `POST /api/ml/chatbot/train` |
| Test | `POST /api/ml/chatbot/predict` |
| Export from chats | `POST /api/ml/chatbot/export-from-chats` |

**Admin UI:** Admin → **Chatbot ML** — upload CSV, add examples, train, test.

Artifacts saved to `backend/app/ml/artifacts/chatbot/`. After training, Aria uses ML intents when confidence ≥ 42%, else rule fallback.

### Real-time chatbot (Aria)
- WebSocket streaming at `/api/chat/ws`
- Rich answers: tables, cards, product KB, account data
- Session history persisted in DB
- Suggested replies per intent

### Phase 2
- **QR UPI payments** with fraud scoring + push notification
- **Scam SMS & phishing URL** detection
- **Financial Advisor AI** (EMI, tax, loan eligibility, goals)
- **Computer vision** stubs (form detect, face, signature, document OCR)
- **Blockchain verification** for transactions
- **Workflow automation** for employees
- **WebSocket** real-time alerts (employee + customer)
- **PWA** manifest + service worker (offline shell)

### ML modules
- **Fraud**: Random Forest + Isolation Forest ensemble
- **NLP**: Intent, entities, sentiment, complaint classification
- **Recommendations**: Financial health score, savings/investment tips

## Project structure

```
ai-banking-ecosystem/
├── backend/app/          # FastAPI + SQLAlchemy + ML
├── frontend/src/         # React + Vite (3 portals)
├── docker-compose.yml
└── README.md
```

## Environment

Copy `.env.example` to `backend/.env` and set `SECRET_KEY` for production.
