# 🏥 Sanjeevani — Multilingual Health Triage Assistant

**Sanjeevani** is a multilingual, protocol-grounded health triage assistant for rural India, powered by **Gemma 4**. It determines **how urgently medical care should be sought** — it never diagnoses diseases.

> **Should the patient seek emergency care, visit a healthcare provider soon, or continue home care while monitoring symptoms?**

---

## ✨ Features

- **Multilingual Input** — Hindi, Kannada, and English
- **Proxy Reporting** — Support for Patient, Caregiver, and ASHA Worker reporters
- **AI-Powered Extraction** — Gemma 4 extracts structured symptoms from natural language
- **Deterministic Safety Layer** — Emergency symptoms are always detected via rule engine (never AI)
- **Protocol-Grounded Reasoning** — 7 clinical triage protocols guide urgency assessment
- **Explainable Output** — Every recommendation explains WHY, never WHAT disease
- **Function Calling** — Automated triage actions (Emergency Referral / Healthcare Referral / Self-Care Logging)

---

## 🏗 Architecture

```
User Input → Gemma Extraction → Safety Layer → Protocol Selection → Gemma Reasoning → Function Calling → Response
     ↑                              ↑                  ↑
  Hindi/Kannada/          Deterministic rules     JSON protocol
  English input           (no AI involved)        files (no DB)
```

### Pipeline Steps

| Step | Component | AI? | Description |
|------|-----------|-----|-------------|
| 1 | User Input | No | Symptom description in any supported language |
| 2 | Symptom Extraction | **Yes** (Gemma) | Structured JSON extraction from natural language |
| 3 | Safety Check | **No** (Rules) | Deterministic emergency symptom detection |
| 4 | Protocol Selection | **No** (Keywords) | Symptom-to-protocol mapping via keyword matching |
| 5 | Triage Reasoning | **Yes** (Gemma) | Protocol-grounded urgency determination |
| 6 | Function Calling | **No** (Python) | Execute appropriate triage action |

---

## 📁 Project Structure

```
Sanjeevani_Gemma/
├── README.md
├── backend/
│   ├── main.py              # FastAPI app with /assess endpoint
│   ├── gemma.py             # Gemma 4 integration (extraction + reasoning)
│   ├── safety.py            # Deterministic emergency rule engine
│   ├── functions.py         # Triage action functions
│   ├── requirements.txt     # Python dependencies
│   ├── .env.example         # Environment variable template
│   └── protocols/           # Clinical triage protocol JSON files
│       ├── adult_general.json
│       ├── respiratory.json
│       ├── gastrointestinal.json
│       ├── neurological.json
│       ├── trauma.json
│       ├── pregnancy.json
│       └── poisoning.json
└── frontend/
    ├── index.html
    ├── vite.config.js
    ├── package.json
    └── src/
        ├── main.jsx
        ├── App.jsx
        ├── index.css
        └── components/
            ├── Header.jsx
            ├── Disclaimer.jsx
            ├── InputForm.jsx
            └── ResultCard.jsx
```

---

## 🚀 Quick Start

### Prerequisites

- **Python 3.10+**
- **Node.js 18+**
- **Google AI Studio API Key** (for Gemma access)

### 1. Backend Setup

```bash
cd backend

# Create and activate virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure API key
cp .env.example .env
# Edit .env and add your GEMINI_API_KEY

# Start the server
uvicorn main:app --reload --port 8000
```

### 2. Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Start dev server (proxies API calls to backend)
npm run dev
```

### 3. Open the App

Visit **http://localhost:5173** in your browser.

---

## 🔑 Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `GEMINI_API_KEY` | Google AI Studio API key | (required) |
| `GEMMA_MODEL` | Gemma model name | `gemma-3-27b-it` |

---

## 🛡 Safety Design

### Emergency symptoms are NEVER delegated to AI

The safety layer (`safety.py`) uses deterministic keyword matching to detect emergencies:

- Difficulty breathing / Cannot breathe
- Loss of consciousness / Unresponsive
- Chest pain
- Uncontrolled / Heavy bleeding
- Seizure / Convulsion
- Snake bite / Poisoning
- Severe burns / Open fracture
- And 15+ more critical symptoms

When any emergency symptom is detected, the urgency is **immediately overridden to EMERGENCY**, regardless of what Gemma's reasoning produces.

### What Sanjeevani Never Does

- ❌ Never diagnoses diseases
- ❌ Never recommends medications or dosages
- ❌ Never claims certainty about conditions
- ❌ Never replaces professional medical advice

---

## 📋 API Reference

### `POST /assess`

**Request:**
```json
{
  "text": "He has had fever for three days and difficulty breathing",
  "language": "English",
  "reporter": "caregiver"
}
```

**Response:**
```json
{
  "urgency": "EMERGENCY",
  "explanation": "The patient has difficulty breathing combined with prolonged fever...",
  "next_steps": ["Go to the nearest emergency facility immediately", "..."],
  "reasoning": "Respiratory protocol red flags triggered...",
  "function_executed": {
    "function": "escalate_emergency",
    "status": "executed",
    "action": "Emergency referral initiated",
    "message": "..."
  },
  "extracted_symptoms": { ... },
  "safety_override": true,
  "triggered_rules": [ ... ],
  "protocols_used": ["Respiratory Symptoms", "General / Adult Symptoms"],
  "disclaimer": "This assistant provides triage guidance only..."
}
```

### `GET /health`

Health check endpoint. Returns `{ "status": "healthy", "protocols_loaded": 7 }`.

---

## 🔧 Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React + Vite + Tailwind CSS v4 |
| Backend | FastAPI + Python |
| AI | Gemma 4 (via Google AI Studio) |
| Storage | JSON protocol files |
| Safety | Deterministic Python rule engine |

---

## 📄 License

Built for hackathon demonstration. Not intended for production medical use.

---

*Sanjeevani — Responsible AI for healthcare accessibility in rural India.*
