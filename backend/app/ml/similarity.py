"""
Stretch feature: "Similar ticket suggestion".
Given a ticket, finds past resolved/closed tickets with similar text using
TF-IDF + cosine similarity (computed on the fly against tickets in the DB).
"""
from typing import List
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def find_similar_tickets(target_text: str, candidates: List[dict], top_n: int = 5) -> List[dict]:
    """
    candidates: list of dicts with keys: id, subject, description, resolution_notes
    Returns top_n most similar candidates with a similarity score, sorted desc.
    """
    if not candidates:
        return []

    corpus = [f"{c['subject']} {c['description']}" for c in candidates]
    corpus.append(target_text)

    vectorizer = TfidfVectorizer(stop_words="english")
    try:
        tfidf_matrix = vectorizer.fit_transform(corpus)
    except ValueError:
        # empty vocabulary edge case
        return []

    target_vec = tfidf_matrix[-1]
    candidate_vecs = tfidf_matrix[:-1]
    sims = cosine_similarity(target_vec, candidate_vecs)[0]

    results = []
    for cand, score in zip(candidates, sims):
        if score > 0.05:  # ignore near-zero noise matches
            results.append({
                "id": cand["id"],
                "subject": cand["subject"],
                "similarity": round(float(score), 3),
                "resolution_notes": cand.get("resolution_notes"),
            })

    results.sort(key=lambda x: x["similarity"], reverse=True)
    return results[:top_n]


# ---- KB auto-suggestion (deflection) ----
KB_ARTICLES = {
    "Password Reset": {
        "title": "Self-Service Password Reset Guide",
        "url": "/kb/password-reset-guide",
        "summary": "Step-by-step guide to reset your password instantly via the self-service portal without waiting for an agent.",
    },
    "VPN": {
        "title": "VPN Connection Troubleshooting",
        "url": "/kb/vpn-troubleshooting",
        "summary": "Common fixes for VPN timeouts, certificate errors, and slow connections.",
    },
    "Network": {
        "title": "Wifi & Network Connectivity Basics",
        "url": "/kb/network-basics",
        "summary": "Quick checks for wifi drops, DNS errors, and shared drive access issues.",
    },
}


def get_kb_suggestion(category: str):
    return KB_ARTICLES.get(category)
