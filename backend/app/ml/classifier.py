"""
Runtime classification service used by the backend.
Loads the trained TF-IDF + Naive Bayes models if present; falls back to a
simple keyword-rule classifier if models haven't been trained yet, so the
app always works out of the box.
"""
from pathlib import Path
from typing import Tuple
import joblib

BASE_DIR = Path(__file__).resolve().parent
MODEL_DIR = BASE_DIR / "model"

_category_model = None
_priority_model = None
_models_loaded = False


def _load_models():
    global _category_model, _priority_model, _models_loaded
    if _models_loaded:
        return
    cat_path = MODEL_DIR / "category_model.joblib"
    pri_path = MODEL_DIR / "priority_model.joblib"
    if cat_path.exists() and pri_path.exists():
        _category_model = joblib.load(cat_path)
        _priority_model = joblib.load(pri_path)
    _models_loaded = True


# --- Keyword fallback (used only if trained models are unavailable) ---
CATEGORY_KEYWORDS = {
    "Password Reset": ["password", "locked out", "login", "log in", "forgot", "credentials", "reset my"],
    "VPN": ["vpn", "remote access", "certificate error", "809"],
    "Hardware": ["laptop", "monitor", "keyboard", "mouse", "battery", "printer", "docking station", "screen cracked", "won't turn on"],
    "Software": ["crash", "install", "license", "application", "app ", "update", "software", "excel", "photoshop"],
    "Access Request": ["access to", "permission", "admin access", "provision", "elevated privileges", "offboarding"],
    "Network": ["wifi", "internet", "network", "dns", "ethernet", "shared drive"],
}

CRITICAL_WORDS = ["entire office", "whole office", "everyone", "production down", "cannot work at all",
                  "urgent", "asap", "critical", "outage", "down for everyone", "whole team", "all floors"]
HIGH_WORDS = ["today", "deadline", "important meeting", "traveling", "remote", "losing my work",
              "keeps crashing", "keeps dropping"]
LOW_WORDS = ["whenever you get a chance", "no rush", "not urgent", "minor", "small issue"]


def _keyword_classify(text: str) -> Tuple[str, str, float]:
    text_l = text.lower()
    best_cat, best_score = "Software", 0
    for cat, keywords in CATEGORY_KEYWORDS.items():
        score = sum(1 for kw in keywords if kw in text_l)
        if score > best_score:
            best_cat, best_score = cat, score

    if any(w in text_l for w in CRITICAL_WORDS):
        priority = "Critical"
    elif any(w in text_l for w in LOW_WORDS):
        priority = "Low"
    elif any(w in text_l for w in HIGH_WORDS):
        priority = "High"
    else:
        priority = "Medium"

    confidence = min(0.5 + best_score * 0.1, 0.95)
    return best_cat, priority, confidence


def classify_ticket(subject: str, description: str) -> dict:
    """
    Returns dict: {category, priority, confidence}
    Uses trained ML models when available, otherwise a keyword-based fallback.
    """
    _load_models()
    text = f"{subject} {description}"

    if _category_model is not None and _priority_model is not None:
        category = _category_model.predict([text])[0]
        priority = _priority_model.predict([text])[0]

        # confidence = max predicted probability for category
        try:
            proba = _category_model.predict_proba([text])[0]
            confidence = float(max(proba))
        except Exception:
            confidence = 0.75

        return {"category": category, "priority": priority, "confidence": round(confidence, 3), "source": "ml_model"}

    category, priority, confidence = _keyword_classify(text)
    return {"category": category, "priority": priority, "confidence": round(confidence, 3), "source": "keyword_fallback"}
