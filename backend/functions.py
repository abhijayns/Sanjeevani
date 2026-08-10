"""
Function Calling Layer for Sanjeevani
Executes triage actions based on urgency level.
"""

import json
import os
from datetime import datetime
from typing import Dict, Any

# Vercel's filesystem is read-only except /tmp
if os.getenv("VERCEL"):
    LOG_DIR = "/tmp/logs"
else:
    LOG_DIR = os.path.join(os.path.dirname(__file__), "logs")
os.makedirs(LOG_DIR, exist_ok=True)

def _log_event(event_type: str, data: Dict[str, Any]) -> str:
    """Log an event to the logs directory."""
    timestamp = datetime.now().isoformat()
    log_entry = {
        "timestamp": timestamp,
        "event_type": event_type,
        **data
    }
    filename = f"{event_type}_{timestamp.replace(':', '-')}.json"
    filepath = os.path.join(LOG_DIR, filename)
    with open(filepath, "w") as f:
        json.dump(log_entry, f, indent=2, ensure_ascii=False)
    return filepath


def _get_resource_suggestion(urgency_upper: str) -> Dict[str, Any]:
    """Provide local resource recommendation based on urgency."""
    if urgency_upper == "EMERGENCY":
        return {
            "contact_number": "108 / 112",
            "facility": "Nearest emergency facility or ambulance service",
            "support_note": "Call emergency services immediately and travel to the nearest emergency care center. If an ASHA worker is nearby, ask them to assist.",
            "follow_up": "Do not delay seeking care if symptoms worsen."
        }

    if urgency_upper in ["VISIT_PROVIDER", "SAME_DAY", "VISIT HEALTHCARE PROVIDER"]:
        return {
            "contact_number": "Local PHC / community health center",
            "facility": "Nearest primary health center or clinic",
            "support_note": "Visit the nearest health facility today. If possible, ask a caregiver or local health worker for help.",
            "follow_up": "Monitor symptoms and return if they worsen or new warning signs appear."
        }

    return {
        "contact_number": "ASHA worker or local clinic",
        "facility": "Community health resource or home monitoring",
        "support_note": "Follow home care guidance and stay in touch with your local health worker if available.",
        "follow_up": "Reassess symptoms after 12-24 hours or sooner if things worsen."
    }


def escalate_emergency(patient_data: Dict[str, Any]) -> Dict[str, Any]:
    """Called when emergency symptoms are detected."""
    log_path = _log_event("emergency", patient_data)
    return {
        "function": "escalate_emergency",
        "status": "executed",
        "action": "Emergency referral initiated",
        "message": "Patient flagged for immediate emergency care. Nearest emergency facility should be contacted.",
        "log": log_path,
        "resource_suggestion": _get_resource_suggestion("EMERGENCY")
    }

def refer_facility(patient_data: Dict[str, Any]) -> Dict[str, Any]:
    """Called when patient needs to visit healthcare provider."""
    log_path = _log_event("referral", patient_data)
    return {
        "function": "refer_facility",
        "status": "executed",
        "action": "Healthcare referral created",
        "message": "Patient should visit the nearest healthcare facility within 24 hours.",
        "log": log_path,
        "resource_suggestion": _get_resource_suggestion("VISIT_PROVIDER")
    }

def log_self_care(patient_data: Dict[str, Any]) -> Dict[str, Any]:
    """Called when home care with monitoring is appropriate."""
    log_path = _log_event("self_care", patient_data)
    return {
        "function": "log_self_care",
        "status": "executed",
        "action": "Self-care plan logged",
        "message": "Home care guidance provided. Patient should monitor symptoms and seek care if condition worsens.",
        "log": log_path,
        "resource_suggestion": _get_resource_suggestion("HOME_CARE")
    }

def execute_function(urgency: str, patient_data: Dict[str, Any]) -> Dict[str, Any]:
    """Execute the appropriate function based on urgency level."""
    urgency_upper = urgency.upper()
    if urgency_upper == "EMERGENCY":
        return escalate_emergency(patient_data)
    elif urgency_upper in ["VISIT_PROVIDER", "SAME_DAY", "VISIT HEALTHCARE PROVIDER"]:
        return refer_facility(patient_data)
    else:
        return log_self_care(patient_data)
