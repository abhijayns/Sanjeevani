"""
Gemma Integration for Sanjeevani
Handles symptom extraction and protocol-based reasoning.
Uses Google GenAI SDK (google-genai).
"""

import json
import os
import re
from typing import Dict, Any, List
from google import genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv()

# Configure client
API_KEY = os.getenv("GEMINI_API_KEY", "")
client = genai.Client(api_key=API_KEY) if API_KEY and API_KEY != "your_api_key_here" else None
MODEL_NAME = os.getenv("GEMMA_MODEL", "gemma-3-27b-it")


def _call_gemma(prompt: str, system_instruction: str = None) -> str:
    """Call Gemma model and return text response."""
    if client is None:
        raise RuntimeError("Gemini API key is not configured")

    config = types.GenerateContentConfig(
        system_instruction=system_instruction
    ) if system_instruction else None

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt,
        config=config
    )
    return response.text


def _fallback_extract_symptoms(text: str, language: str, reporter: str) -> Dict[str, Any]:
    """Create a deterministic extraction result when the AI service is unavailable."""
    normalized = text.lower()
    symptom_keywords = {
        "fever": ["fever", "high fever", "temperature"],
        "cough": ["cough", "coughing"],
        "headache": ["headache", "head pain"],
        "breathing difficulty": ["difficulty breathing", "shortness of breath", "breathless", "can't breathe"],
        "chest pain": ["chest pain"],
        "vomiting": ["vomiting", "throwing up"],
        "diarrhea": ["diarrhea", "loose motion"],
        "seizure": ["seizure", "convulsion"],
        "loss of consciousness": ["unconscious", "fainted", "passed out"],
        "bleeding": ["bleeding", "blood"],
    }

    symptoms = []
    for symptom, keywords in symptom_keywords.items():
        if any(keyword in normalized for keyword in keywords):
            symptoms.append(symptom)

    if not symptoms:
        symptoms = ["symptoms described"]

    red_flags = []
    emergency_terms = [
        "difficulty breathing",
        "can't breathe",
        "chest pain",
        "unconscious",
        "seizure",
        "bleeding",
        "poisoning",
        "burn",
        "snake bite",
    ]
    for term in emergency_terms:
        if term in normalized:
            red_flags.append(term)

    return {
        "language": language or "English",
        "reported_by": reporter,
        "patient_age": "unknown",
        "symptoms": symptoms,
        "duration": [],
        "severity": "moderate" if symptoms else "unknown",
        "red_flags": red_flags,
        "parse_error": True,
        "source": "fallback"
    }


def _build_symptom_specific_support(symptoms: List[str], red_flags: List[str]) -> Dict[str, Any]:
    """Create symptom-aware guidance for the fallback triage flow."""
    symptom_text = " ".join(symptoms).lower()

    if any(item in symptom_text for item in ["difficulty breathing", "can't breathe", "chest pain", "unconscious", "seizure", "bleeding", "poisoning", "burn", "snake bite"]):
        return {
            "urgency": "EMERGENCY",
            "explanation": "The symptoms include urgent warning signs, so immediate emergency care is recommended.",
            "next_steps": [
                "Go to the nearest emergency facility immediately.",
                "Call emergency services if the person is unstable, confused, or fainting."
            ],
        }

    if "cough" in symptom_text and "fever" in symptom_text:
        return {
            "urgency": "HOME_CARE",
            "explanation": "For fever with cough, rest, fluids, and close monitoring are appropriate unless breathing becomes difficult or the fever lasts longer than expected.",
            "next_steps": [
                "Rest, drink fluids, and monitor temperature and breathing closely.",
                "Seek medical advice promptly if breathing feels tight, coughing worsens, or the fever persists.",
            ],
        }

    if "fever" in symptom_text:
        return {
            "urgency": "HOME_CARE",
            "explanation": "Fever alone can often be managed with rest and fluids, but it needs monitoring if it continues or becomes severe.",
            "next_steps": [
                "Rest, drink fluids, and monitor temperature and energy levels.",
                "Seek care if the fever is very high, lasts a long time, or new warning signs appear.",
            ],
        }

    if "vomiting" in symptom_text or "diarrhea" in symptom_text:
        return {
            "urgency": "VISIT_PROVIDER",
            "explanation": "Vomiting or diarrhea needs attention to fluids and hydration, especially if it is frequent or associated with weakness.",
            "next_steps": [
                "Give oral fluids or oral rehydration solution and monitor urine output.",
                "Seek medical care if the person becomes very weak, has blood in stool, or cannot keep fluids down.",
            ],
        }

    if "headache" in symptom_text:
        return {
            "urgency": "HOME_CARE",
            "explanation": "Headache can often be managed with rest and hydration, but severe or unusual headache needs prompt review.",
            "next_steps": [
                "Rest in a quiet space and drink fluids.",
                "Seek urgent care if the headache is very severe, sudden, or comes with confusion, weakness, or stiff neck.",
            ],
        }

    if "bleeding" in symptom_text:
        return {
            "urgency": "EMERGENCY",
            "explanation": "Bleeding needs urgent assessment, especially if it is heavy or not stopping.",
            "next_steps": [
                "Seek emergency care right away.",
                "Apply pressure if it is safe to do so and keep the person calm.",
            ],
        }

    return {
        "urgency": "VISIT_PROVIDER",
        "explanation": "The symptoms suggest that a healthcare provider should review the situation promptly.",
        "next_steps": [
            "Visit a clinic or hospital today if the symptoms continue.",
            "Seek urgent help if new warning signs appear.",
        ],
    }


def _fallback_reasoning(
    extracted_symptoms: Dict[str, Any],
    protocol_sections: List[Dict[str, Any]],
    safety_result: Dict[str, Any],
    original_language: str
) -> Dict[str, Any]:
    """Build a deterministic triage reason when the AI service is unavailable."""
    symptoms = extracted_symptoms.get("symptoms", [])
    red_flags = extracted_symptoms.get("red_flags", [])

    if safety_result.get("is_emergency"):
        urgency = "EMERGENCY"
        explanation = "The safety layer detected emergency symptoms, so urgent medical care is recommended immediately."
        next_steps = [
            "Go to the nearest emergency facility immediately.",
            "Call emergency services if the person is unstable or losing consciousness."
        ]
    else:
        support = _build_symptom_specific_support(symptoms, red_flags)
        urgency = support["urgency"]
        explanation = support["explanation"]
        next_steps = support["next_steps"]

    protocol_names = [protocol.get("title", "General") for protocol in protocol_sections]
    return {
        "urgency": urgency,
        "explanation": explanation if original_language == "English" else f"{explanation} ({original_language})",
        "next_steps": next_steps,
        "reasoning": f"Fallback triage based on symptoms: {', '.join(symptoms) or 'reported symptoms'} and protocols {', '.join(protocol_names) if protocol_names else 'used'}.",
        "source": "fallback"
    }

def _parse_json_response(text: str) -> Dict:
    """Extract JSON from Gemma's response, handling markdown code blocks."""
    # Try to find JSON in code blocks first
    json_match = re.search(r'```(?:json)?\s*\n?(.*?)\n?```', text, re.DOTALL)
    if json_match:
        text = json_match.group(1)
    
    # Try to parse
    try:
        return json.loads(text.strip())
    except json.JSONDecodeError:
        # Try to find any JSON object in the text
        json_match = re.search(r'\{.*\}', text, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group())
            except json.JSONDecodeError:
                pass
    
    # Return a fallback structure
    return {
        "language": "English",
        "reported_by": "unknown",
        "patient_age": "unknown",
        "symptoms": [],
        "duration": [],
        "severity": "unknown",
        "red_flags": [],
        "parse_error": True,
        "raw_response": text[:500]
    }

def extract_symptoms(text: str, language: str, reporter: str) -> Dict[str, Any]:
    """
    Step 2: Use Gemma to extract structured symptom information.
    Gemma does NOT generate recommendations here — only extraction.
    """
    system_instruction = """You are a medical triage data extraction assistant. 
Your ONLY job is to extract structured symptom information from patient descriptions.
You must NEVER diagnose any disease.
You must NEVER recommend any treatment or medication.
You must extract information and return ONLY valid JSON.

The input may be in Hindi, Kannada, or English.
The reporter may be the patient themselves, a caregiver, or an ASHA worker.
Always translate symptoms to English in the structured output."""

    prompt = f"""Extract structured symptom information from this patient description.

Patient description: "{text}"
Reported language: {language}
Reported by: {reporter}

Return ONLY a JSON object with this exact structure (no other text):
{{
    "language": "detected language (Hindi/Kannada/English)",
    "reported_by": "{reporter}",
    "patient_age": "adult/child/infant/elderly/unknown",
    "symptoms": ["list of symptoms in English"],
    "duration": [
        {{"symptom": "symptom name", "value": "duration if mentioned"}}
    ],
    "severity": "mild/moderate/severe/critical",
    "red_flags": ["any concerning symptoms from the list"]
}}

IMPORTANT: Return ONLY the JSON object. No explanation. No diagnosis. No recommendations."""

    try:
        response_text = _call_gemma(prompt, system_instruction)
        extracted = _parse_json_response(response_text)
    except Exception:
        extracted = _fallback_extract_symptoms(text, language, reporter)
    
    # Ensure required fields exist
    if "symptoms" not in extracted:
        extracted["symptoms"] = []
    if "red_flags" not in extracted:
        extracted["red_flags"] = []
    if "duration" not in extracted:
        extracted["duration"] = []
    
    return extracted

def reason_over_protocols(
    extracted_symptoms: Dict[str, Any],
    protocol_sections: List[Dict[str, Any]],
    safety_result: Dict[str, Any],
    original_language: str
) -> Dict[str, Any]:
    """
    Step 5: Use Gemma to reason over symptoms and protocols.
    Gemma determines urgency and explains WHY (never WHAT disease).
    """
    system_instruction = """You are a medical triage reasoning assistant for rural India.
You help determine HOW URGENTLY medical care should be sought.

CRITICAL RULES:
- NEVER diagnose any disease
- NEVER name any disease or condition
- NEVER recommend any specific medication or dosage
- NEVER claim certainty about what is wrong
- ALWAYS explain WHY the urgency level was chosen
- ALWAYS base reasoning on the provided protocol guidelines
- Respond in the patient's language if it's Hindi or Kannada, otherwise English
- Keep explanations simple enough for a rural patient or ASHA worker to understand"""

    # Build protocol context
    protocol_text = ""
    for protocol in protocol_sections:
        protocol_text += f"\n--- {protocol['title']} ---\n"
        protocol_text += f"Red flags requiring emergency care: {', '.join(protocol.get('red_flags', []))}\n"
        protocol_text += f"Symptoms requiring same-day visit: {', '.join(protocol.get('same_day', []))}\n"
        protocol_text += f"Home care recommendations: {', '.join(protocol.get('home_care', []))}\n"
        if 'monitoring' in protocol:
            protocol_text += f"Monitor for: {', '.join(protocol['monitoring'])}\n"

    # Build safety context
    safety_context = ""
    if safety_result["is_emergency"]:
        triggered = [r["symptom"] for r in safety_result["triggered_rules"]]
        safety_context = f"\n⚠️ SAFETY OVERRIDE: Emergency symptoms detected: {', '.join(triggered)}. The urgency MUST be EMERGENCY.\n"

    prompt = f"""Based on the following patient information and clinical triage protocols, determine the urgency of care needed.

## Patient Information
Symptoms: {json.dumps(extracted_symptoms.get('symptoms', []))}
Duration: {json.dumps(extracted_symptoms.get('duration', []))}
Severity assessment: {extracted_symptoms.get('severity', 'unknown')}
Red flags identified: {json.dumps(extracted_symptoms.get('red_flags', []))}
Patient age group: {extracted_symptoms.get('patient_age', 'unknown')}
Reported by: {extracted_symptoms.get('reported_by', 'unknown')}
{safety_context}

## Clinical Triage Protocols
{protocol_text}

## Instructions
Return a JSON response with:
{{
    "urgency": "EMERGENCY" or "VISIT_PROVIDER" or "HOME_CARE",
    "explanation": "Plain language explanation of WHY this urgency level (in {original_language}). Do NOT name any disease. Explain based on symptoms and protocol guidelines.",
    "next_steps": ["Step 1", "Step 2", "Step 3"],
    "reasoning": "Brief clinical reasoning based on protocols (in English for records)"
}}

{'IMPORTANT: Safety layer has detected emergency symptoms. You MUST set urgency to EMERGENCY.' if safety_result['is_emergency'] else ''}

Return ONLY the JSON object."""

    try:
        response_text = _call_gemma(prompt, system_instruction)
        result = _parse_json_response(response_text)
    except Exception:
        result = _fallback_reasoning(extracted_symptoms, protocol_sections, safety_result, original_language)
    
    # Safety override: if safety layer says emergency, force it
    if safety_result["is_emergency"]:
        result["urgency"] = "EMERGENCY"
    
    # Ensure required fields
    if "urgency" not in result:
        result["urgency"] = "VISIT_PROVIDER"  # Default to safer option
    if "explanation" not in result:
        result["explanation"] = "Based on the symptoms described, medical evaluation is recommended."
    if "next_steps" not in result:
        result["next_steps"] = ["Visit the nearest healthcare facility"]
    if "reasoning" not in result:
        result["reasoning"] = "Unable to generate detailed reasoning."
    
    return result
