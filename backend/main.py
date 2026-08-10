"""
Sanjeevani – Health Triage Assistant API
Main FastAPI application orchestrating the triage pipeline.
"""

import json
import os
from typing import Optional
from fastapi import FastAPI, HTTPException, APIRouter
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from safety import check_safety
from gemma import extract_symptoms, reason_over_protocols
from functions import execute_function

app = FastAPI(
    title="Sanjeevani",
    description="Multilingual health triage assistant for rural India",
    version="1.0.0",
)

# CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Load protocols at startup
PROTOCOLS_DIR = os.path.join(os.path.dirname(__file__), "protocols")
PROTOCOLS = {}

def load_protocols():
    """Load all protocol JSON files from the protocols directory."""
    global PROTOCOLS
    for filename in os.listdir(PROTOCOLS_DIR):
        if filename.endswith(".json"):
            filepath = os.path.join(PROTOCOLS_DIR, filename)
            with open(filepath, "r") as f:
                protocol = json.load(f)
                PROTOCOLS[filename.replace(".json", "")] = protocol

@app.on_event("startup")
async def startup():
    load_protocols()

# Request/Response models
class AssessmentRequest(BaseModel):
    text: str
    language: str = "English"
    reporter: str = "patient"

class AssessmentResponse(BaseModel):
    urgency: str
    explanation: str
    next_steps: list
    reasoning: str
    function_executed: dict
    extracted_symptoms: dict
    resource_suggestion: dict
    handover_summary: dict
    explanation_breakdown: dict
    follow_up_plan: dict | None = None
    safety_override: bool
    triggered_rules: list
    protocols_used: list
    disclaimer: str = "This assistant provides triage guidance only. It does not diagnose disease. Always consult a qualified healthcare professional."


def select_protocols(symptoms: list, red_flags: list) -> list:
    """
    Step 4: Select relevant protocol sections based on extracted symptoms.
    Simple keyword matching — no AI needed.
    """
    selected = []
    all_terms = [s.lower() for s in symptoms + red_flags]
    combined_text = " ".join(all_terms)
    
    for name, protocol in PROTOCOLS.items():
        trigger_symptoms = [t.lower() for t in protocol.get("trigger_symptoms", [])]
        for trigger in trigger_symptoms:
            if any(trigger in term or term in trigger for term in all_terms):
                if protocol not in selected:
                    selected.append(protocol)
                break
    
    # If no protocols matched, load adult_general as fallback
    if not selected and "adult_general" in PROTOCOLS:
        selected.append(PROTOCOLS["adult_general"])
    
    return selected


def build_handover_summary(
    extracted: dict,
    reasoning_result: dict,
    urgency: str,
    protocol_names: list,
    language: str,
    reporter: str,
    original_text: str
) -> dict:
    symptoms = extracted.get("symptoms", [])
    red_flags = extracted.get("red_flags", [])
    duration = extracted.get("duration", [])
    severity = extracted.get("severity", "unknown")

    structured = {
        "urgency": urgency,
        "reported_by": reporter,
        "language": language,
        "symptoms": symptoms,
        "red_flags": red_flags,
        "duration": duration,
        "severity": severity,
        "protocols": protocol_names,
        "suggested_next_steps": reasoning_result.get("next_steps", []),
    }

    duration_text = ", ".join(
        [f"{item.get('symptom', 'symptom')} ({item.get('value', 'unknown')})" for item in duration]
    ) or "Not specified"

    summary_text = (
        f"Urgency: {urgency}\n"
        f"Reported by: {reporter}\n"
        f"Language: {language}\n"
        f"Symptoms: {', '.join(symptoms) or 'Not specified'}\n"
        f"Red flags: {', '.join(red_flags) or 'None'}\n"
        f"Duration: {duration_text}\n"
        f"Severity: {severity}\n"
        f"Protocols: {', '.join(protocol_names) if protocol_names else 'General'}\n"
        f"Reasoning: {reasoning_result.get('reasoning', '')}\n"
        f"Next steps: {'; '.join(reasoning_result.get('next_steps', []))}"
    )

    english_summary_text = summary_text if language == "English" else (
        f"Doctor handover summary (English):\n{summary_text}"
    )

    return {
        "structured": structured,
        "summary_text": summary_text,
        "english_summary_text": english_summary_text,
        "original_text": original_text
    }


def build_explanation_breakdown(
    extracted: dict,
    selected_protocols: list,
    reasoning_result: dict,
    safety_result: dict
) -> dict:
    return {
        "detected_symptoms": extracted.get("symptoms", []),
        "red_flags": extracted.get("red_flags", []),
        "protocols": [p.get("title", "Unknown") for p in selected_protocols],
        "safety_override": safety_result.get("is_emergency", False),
        "reasoning": reasoning_result.get("reasoning", ""),
        "next_steps": reasoning_result.get("next_steps", []),
    }


def build_follow_up_plan(urgency: str) -> Optional[dict]:
    urgency_upper = urgency.upper()
    if urgency_upper == "HOME_CARE":
        return {
            "reassess_in_hours": 12,
            "message": "Reassess symptoms after 12 hours or sooner if they worsen.",
            "watch_for": [
                "Faster or difficult breathing",
                "High fever or persistent fever",
                "Increased weakness or confusion",
                "New bleeding or severe pain"
            ]
        }

    if urgency_upper in ["VISIT_PROVIDER", "SAME_DAY", "VISIT HEALTHCARE PROVIDER"]:
        return {
            "reassess_if": "symptoms worsen or persist for more than 24 hours",
            "message": "Return for a follow-up evaluation if there is no improvement or if warning signs appear.",
            "watch_for": [
                "Worsening pain",
                "New red flags",
                "Unable to eat or drink",
                "Increasing weakness"
            ]
        }

    return {
        "reassess_if": "symptoms worsen or change",
        "message": "Seek care again immediately if the condition deteriorates.",
        "watch_for": [
            "New emergency symptoms",
            "Uncontrolled bleeding",
            "Confusion or loss of consciousness"
        ]
    }


# -----------------------------------------------------------
# Routes via APIRouter (mounted at both / and /api)
# -----------------------------------------------------------
router = APIRouter()

@router.get("/health")
async def health_check():
    return {"status": "healthy", "protocols_loaded": len(PROTOCOLS)}

@router.post("/assess", response_model=AssessmentResponse)
async def assess_symptoms(request: AssessmentRequest):
    """
    Main triage endpoint.
    Orchestrates the full pipeline: extract → safety → protocols → reason → function.
    """
    try:
        # Step 2: Extract structured symptoms using Gemma
        extracted = extract_symptoms(request.text, request.language, request.reporter)
        
        symptoms = extracted.get("symptoms", [])
        red_flags = extracted.get("red_flags", [])
        
        # Step 3: Deterministic safety check
        safety_result = check_safety(symptoms, red_flags, request.text)
        
        # Step 4: Select relevant protocols
        selected_protocols = select_protocols(symptoms, red_flags)
        protocol_names = [p.get("title", "Unknown") for p in selected_protocols]
        
        # Step 5: Gemma reasoning over protocols
        reasoning_result = reason_over_protocols(
            extracted, selected_protocols, safety_result, request.language
        )
        
        urgency = reasoning_result.get("urgency", "VISIT_PROVIDER")
        
        # Safety override
        if safety_result["is_emergency"]:
            urgency = "EMERGENCY"
        
        # Step 6: Execute appropriate function
        patient_data = {
            "symptoms": symptoms,
            "red_flags": red_flags,
            "urgency": urgency,
            "language": request.language,
            "reporter": request.reporter,
            "original_text": request.text
        }
        function_result = execute_function(urgency, patient_data)
        handover_summary = build_handover_summary(
            extracted,
            reasoning_result,
            urgency,
            protocol_names,
            request.language,
            request.reporter,
            request.text
        )
        explanation_breakdown = build_explanation_breakdown(
            extracted,
            selected_protocols,
            reasoning_result,
            safety_result
        )
        follow_up_plan = build_follow_up_plan(urgency)
        
        return AssessmentResponse(
            urgency=urgency,
            explanation=reasoning_result.get("explanation", ""),
            next_steps=reasoning_result.get("next_steps", []),
            reasoning=reasoning_result.get("reasoning", ""),
            function_executed=function_result,
            extracted_symptoms=extracted,
            resource_suggestion=function_result.get("resource_suggestion", {}),
            handover_summary=handover_summary,
            explanation_breakdown=explanation_breakdown,
            follow_up_plan=follow_up_plan,
            safety_override=safety_result["is_emergency"],
            triggered_rules=safety_result.get("triggered_rules", []),
            protocols_used=protocol_names
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Mount router at root (local dev via proxy) and /api (Vercel production)
app.include_router(router)
app.include_router(router, prefix="/api")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)
