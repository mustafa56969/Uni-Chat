import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def build_kb_index(records: list[dict]):
    if not records:
        return None, None
    vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
    matrix = vectorizer.fit_transform([r["corpus_text"] for r in records])
    return vectorizer, matrix


def search_kb(query: str, vectorizer, matrix, records: list[dict], threshold: float = 0.08) -> dict:
    if not records or vectorizer is None or matrix is None:
        return {
            "answer": "No `.txt` dataset entries found in the directory.",
            "source": "Empty Dataset",
            "score": 0.0,
        }

    q_vec = vectorizer.transform([query])
    scores = cosine_similarity(q_vec, matrix).flatten()
    best_idx = int(np.argmax(scores))
    best_score = float(scores[best_idx])

    if best_score < threshold:
        topics = ", ".join(sorted({r["section"] for r in records}))
        return {
            "answer": f'No confident match for **"{query}"**.\n\nAvailable topics: **{topics}**.',
            "source": "No Match",
            "score": best_score,
        }

    best = records[best_idx]
    return {
        "answer": best["answer"],
        "source": f"{best['file']} • {best['section']}",
        "score": best_score,
    }
