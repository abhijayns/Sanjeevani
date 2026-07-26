import json
import os
from pathlib import Path
from typing import Any, Dict, List

import streamlit as st

from prompts import (
    EXTRACTION_SYSTEM_PROMPT,
    RESPONSE_SYSTEM_PROMPT,
)


QUEUE_PATH = Path(__file__).resolve().parent / "offline_queue.json"

EMERGENCY_KEYWORDS = [
    "severe breathing difficulty",
    "difficulty breathing",
    "chest pain",
    "loss of consciousness",
    "fainting",
    "uncontrolled bleeding",
    "severe bleeding",
    "blue lips",
    "cannot breathe",
    "convulsion",
    "seizure",
    "not able to wake",
]

MOCK_PROTOCOLS = {
    "fever_and_breathing": "If fever persists for more than two days and breathing difficulty is present, seek same-day medical care at the nearest health centre.",
    "fever_and_dehydration": "If fever is high and there is decreased urine, dizziness, or dry mouth, seek urgent care today.",
    "pain_and_bleeding": "If severe pain or uncontrolled bleeding is present, seek emergency care immediately.",
    "persistent_cough": "If cough has lasted more than a week or is worsening, seek care soon, especially if breathing is affected.",
    "general_self_care": "If symptoms are mild and there are no red flags, continue home care and monitor closely.",
}


def load_queue() -> List[Dict[str, Any]]:
    """Load queued patient messages from disk if the file exists."""
    if not QUEUE_PATH.exists():
        return []
    try:
        with QUEUE_PATH.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
            return data if isinstance(data, list) else []
    except json.JSONDecodeError:
        return []


def save_queue(queue: List[Dict[str, Any]]) -> None:
    """Persist queued patient messages to disk."""
    with QUEUE_PATH.open("w", encoding="utf-8") as handle:
        json.dump(queue, handle, ensure_ascii=False, indent=2)


@st.cache_data(show_spinner=False)
def detect_language(user_input: str) -> str:
    """Heuristically detect whether the user wrote in Hindi, Kannada, or English."""
    if any(ord(char) > 127 for char in user_input):
        if any("\u0900" <= char <= "\u097F" for char in user_input):
            return "Hindi"
        if any("\u0C80" <= char <= "\u0CFF" for char in user_input):
            return "Kannada"
    return "English"


def call_llm(messages: List[Dict[str, str]], model: str | None = None) -> str:
    """
    Call an OpenAI-compatible LLM endpoint.
    This supports local servers such as Ollama or a hosted API endpoint.
    If no API credentials are available, it falls back to a deterministic local response.
    """
    try:
        from openai import OpenAI
    except ImportError:
        return ""

    api_key = os.getenv("OPENAI_API_KEY", "dummy")
    base_url = os.getenv("OPENAI_BASE_URL")
    selected_model = model or os.getenv("OPENAI_MODEL", "gpt-4o-mini")

    if not api_key or api_key == "dummy":
        return ""

    try:
        client = OpenAI(api_key=api_key, base_url=base_url) if base_url else OpenAI(api_key=api_key)
        response = client.chat.completions.create(
            model=selected_model,
            messages=messages,
            temperature=0,
        )
        return response.choices[0].message.content or ""
    except Exception:
        return ""


def extract_symptoms(user_input: str) -> Dict[str, Any]:
    """Step 2: send the user message to the LLM and force a JSON schema response."""
    messages = [
        {"role": "system", "content": EXTRACTION_SYSTEM_PROMPT},
        {"role": "user", "content": user_input},
    ]

    llm_output = call_llm(messages)
    if llm_output:
        try:
            parsed = json.loads(llm_output)
            if isinstance(parsed, dict):
                return {
                    "Symptoms": parsed.get("Symptoms", []),
                    "Duration": parsed.get("Duration", "Unknown"),
                    "Severity": parsed.get("Severity", "Unknown"),
                    "Patient_Context": parsed.get("Patient_Context", "Self-report"),
                    "Red_flag_Indicators": parsed.get("Red_flag_Indicators", []),
                }
        except json.JSONDecodeError:
            pass

    # Deterministic fallback if the LLM is unavailable.
    return {
        "Symptoms": [user_input],
        "Duration": "Unknown",
        "Severity": "Unknown",
        "Patient_Context": "Self-report",
        "Red_flag_Indicators": [],
    }


def escalate_emergency() -> None:
    """Step 6: display an emergency UI banner."""
    st.error("🚨 EMERGENCY: Seek immediate medical care or call emergency services now.")


def refer_facility() -> None:
    """Step 6: show a facility referral message."""
    st.info("🏥 Please visit the nearest Primary Health Centre or community health worker today.")


def log_self_care(home_care_text: str) -> None:
    """Step 6: record simple home-care instructions."""
    st.success("🧡 Home-care guidance recorded for follow-up and observation.")
    st.session_state.setdefault("self_care_log", []).append(home_care_text)


def check_safety_gate(extracted_json: Dict[str, Any]) -> Dict[str, Any] | None:
    """Step 3: hardcoded logic to identify emergency keywords without using the LLM."""
    combined_text = " ".join(extracted_json.get("Symptoms", []) + extracted_json.get("Red_flag_Indicators", [])).lower()
    matched_keywords = [keyword for keyword in EMERGENCY_KEYWORDS if keyword.lower() in combined_text]

    if matched_keywords:
        escalate_emergency()
        return {
            "category": "Emergency",
            "urgency_level": "Immediate emergency care",
            "reason": f"Matched emergency keywords: {', '.join(matched_keywords)}",
            "recommended_next_steps": ["Call emergency services or go to the nearest emergency department immediately."],
            "home_care_guidance": [],
            "explanation": "The symptoms suggest a high-risk situation that requires immediate professional care.",
        }
    return None


def retrieve_protocol(extracted_json: Dict[str, Any]) -> str:
    """Step 4: retrieve a mock protocol based on the extracted symptoms."""
    symptoms_text = " ".join(extracted_json.get("Symptoms", [])).lower()
    red_flag_text = " ".join(extracted_json.get("Red_flag_Indicators", [])).lower()

    if "fever" in symptoms_text and "breathing" in symptoms_text or "breathing" in red_flag_text:
        return MOCK_PROTOCOLS["fever_and_breathing"]
    if "fever" in symptoms_text and ("dehydration" in symptoms_text or "dry mouth" in symptoms_text):
        return MOCK_PROTOCOLS["fever_and_dehydration"]
    if "bleeding" in symptoms_text or "pain" in symptoms_text and ("severe" in symptoms_text or "blood" in symptoms_text):
        return MOCK_PROTOCOLS["pain_and_bleeding"]
    if "cough" in symptoms_text:
        return MOCK_PROTOCOLS["persistent_cough"]
    return MOCK_PROTOCOLS["general_self_care"]


def generate_response(extracted_json: Dict[str, Any], protocol_text: str, original_language: str) -> Dict[str, Any]:
    """Step 5: ask the LLM to generate a safe, non-diagnostic response in the user's language."""
    user_prompt = (
        f"Original language: {original_language}\n"
        f"Extracted symptom JSON: {json.dumps(extracted_json, ensure_ascii=False)}\n"
        f"Protocol text: {protocol_text}\n"
        "Return ONLY a JSON object with the keys: 'category', 'urgency_level', 'recommended_next_steps', "
        "'home_care_guidance', 'explanation'. "
        "Use the patient's original language. Do not diagnose illness. Do not say 'you might have X'. "
        "Category must be one of Emergency, Soon, or Later."
    )

    messages = [
        {"role": "system", "content": RESPONSE_SYSTEM_PROMPT},
        {"role": "user", "content": user_prompt},
    ]

    llm_output = call_llm(messages)
    if llm_output:
        try:
            parsed = json.loads(llm_output)
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            pass

    # Fallback response if the LLM is unavailable.
    return {
        "category": "Soon",
        "urgency_level": "Seek care soon",
        "recommended_next_steps": ["Contact a local health worker or visit a nearby clinic if symptoms worsen."],
        "home_care_guidance": ["Rest, drink fluids, and monitor symptoms closely."],
        "explanation": "The information suggests mild symptoms that need observation and prompt follow-up if they worsen.",
    }


def trigger_action(category: str, response_payload: Dict[str, Any]) -> None:
    """Step 6: map the LLM category to the relevant safety function."""
    normalized = category.strip().lower()
    if normalized == "emergency":
        escalate_emergency()
    elif normalized == "soon":
        refer_facility()
    else:
        log_self_care("\n".join(response_payload.get("home_care_guidance", [])))


def process_pipeline(user_input: str) -> Dict[str, Any]:
    """Run the full 6-step triage pipeline."""
    extracted = extract_symptoms(user_input)
    safety_result = check_safety_gate(extracted)
    if safety_result:
        return safety_result

    protocol_text = retrieve_protocol(extracted)
    original_language = detect_language(user_input)
    response_payload = generate_response(extracted, protocol_text, original_language)
    trigger_action(response_payload.get("category", "Later"), response_payload)
    return response_payload


def render_chat_history() -> None:
    """Show the conversation history in the UI."""
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.write(message["content"])


def append_message(role: str, content: str) -> None:
    """Store a chat message in session state."""
    st.session_state.messages.append({"role": role, "content": content})


def process_offline_queue() -> None:
    """Process pending messages saved while the app was offline."""
    queue = load_queue()
    if not queue:
        return

    st.session_state.messages.append({"role": "assistant", "content": "Processing queued reports from offline mode..."})
    for item in queue:
        result = process_pipeline(item["user_input"])
        append_message("assistant", render_result_as_text(result, item["user_input"]))
    save_queue([])


def render_result_as_text(result: Dict[str, Any], original_input: str) -> str:
    """Format the triage result for user display."""
    lines = [
        f"Input: {original_input}",
        f"Category: {result.get('category', 'Later')}",
        f"Urgency: {result.get('urgency_level', 'Seek follow-up')}",
        "Next steps:",
    ]
    for step in result.get("recommended_next_steps", []):
        lines.append(f"- {step}")
    lines.append("Home care:")
    for step in result.get("home_care_guidance", []):
        lines.append(f"- {step}")
    lines.append(f"Why: {result.get('explanation', 'Please seek professional care if symptoms worsen.')}")
    return "\n".join(lines)


def main() -> None:
    """Main Streamlit application entry point."""
    st.set_page_config(page_title="Sanjeevani", page_icon="🩺", layout="centered")
    st.title("Sanjeevani: The First Conversation Before the Doctor")
    st.warning("Sanjeevani does not diagnose illnesses and is not a substitute for professional medical care.")

    st.session_state.setdefault("messages", [
        {"role": "assistant", "content": "Hello! Describe your symptoms in Hindi, Kannada, or English and I will help you decide the urgency of care."}
    ])
    st.session_state.setdefault("self_care_log", [])
    st.session_state.setdefault("offline_mode", False)
    st.session_state.setdefault("was_offline", False)

    with st.sidebar:
        offline_mode = st.toggle("Offline Mode", value=st.session_state.offline_mode, key="offline_mode")
        st.caption("When offline, your input is saved locally and processed later when you reconnect.")
        if st.session_state.get("self_care_log"):
            st.subheader("Home-care log")
            for item in st.session_state.self_care_log:
                st.write(f"- {item}")

    if st.session_state.offline_mode and not st.session_state.was_offline:
        st.session_state.was_offline = True
    elif not st.session_state.offline_mode and st.session_state.was_offline:
        process_offline_queue()
        st.session_state.was_offline = False

    render_chat_history()

    prompt = st.chat_input("Describe fever, breathing difficulty, pain, or other symptoms...")
    if prompt:
        append_message("user", prompt)
        with st.chat_message("user"):
            st.write(prompt)

        if st.session_state.offline_mode:
            queue = load_queue()
            queue.append({"user_input": prompt})
            save_queue(queue)
            with st.chat_message("assistant"):
                st.write("Saved in offline queue. Your message will be reviewed when you switch back to online mode.")
        else:
            result = process_pipeline(prompt)
            with st.chat_message("assistant"):
                st.write(render_result_as_text(result, prompt))


if __name__ == "__main__":
    main()
