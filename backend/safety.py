"""
Deterministic Safety Layer for Sanjeevani
This module implements rule-based emergency detection.
Never relies on AI/LLM for emergency detection.
"""

from typing import List, Dict, Any

# Emergency symptoms that ALWAYS override AI reasoning
EMERGENCY_KEYWORDS = [
    "difficulty breathing",
    "cannot breathe",
    "breathless",
    "loss of consciousness",
    "unconscious",
    "unresponsive",
    "chest pain",
    "uncontrolled bleeding",
    "heavy bleeding",
    "seizure",
    "convulsion",
    "blue lips",
    "choking",
    "severe burn",
    "snake bite",
    "poisoning",
    "ingestion of chemical",
    "pesticide",
    "overdose",
    "no pulse",
    "not breathing",
    "severe head injury",
    "spinal injury",
    "crush injury",
    "eclampsia",
    "heavy vaginal bleeding",
    "open fracture",
    "suicidal",
    "self harm",
]

def check_safety(symptoms: List[str], red_flags: List[str], raw_text: str = "") -> Dict[str, Any]:
    """
    Deterministic emergency check.
    Returns whether this is an emergency and which rules triggered.
    """
    triggered_rules = []
    
    # Check extracted symptoms against emergency keywords
    for symptom in symptoms:
        symptom_lower = symptom.lower().strip()
        for keyword in EMERGENCY_KEYWORDS:
            if keyword in symptom_lower or symptom_lower in keyword:
                triggered_rules.append({
                    "source": "extracted_symptom",
                    "symptom": symptom,
                    "matched_rule": keyword
                })
    
    # Check red flags from extraction
    for flag in red_flags:
        flag_lower = flag.lower().strip()
        for keyword in EMERGENCY_KEYWORDS:
            if keyword in flag_lower or flag_lower in keyword:
                triggered_rules.append({
                    "source": "red_flag",
                    "symptom": flag,
                    "matched_rule": keyword
                })
    
    # Also check raw text for emergency keywords
    raw_lower = raw_text.lower()
    for keyword in EMERGENCY_KEYWORDS:
        if keyword in raw_lower:
            # Avoid duplicates
            already = any(r["matched_rule"] == keyword for r in triggered_rules)
            if not already:
                triggered_rules.append({
                    "source": "raw_text",
                    "symptom": keyword,
                    "matched_rule": keyword
                })
    
    is_emergency = len(triggered_rules) > 0
    
    return {
        "is_emergency": is_emergency,
        "triggered_rules": triggered_rules,
        "override_urgency": "EMERGENCY" if is_emergency else None
    }
