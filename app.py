import os
from datetime import datetime
import streamlit as st

try:
    from google import genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False

from loader import append_qa_to_txt, list_txt_files, load_datasets, save_txt_file
from retriever import build_kb_index, search_kb

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

st.set_page_config(
    page_title="University Chatbot • M3E",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ------------------------------------------------------------------ CSS
st.html(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

:root {
    --bg: #0b110e; --surface: #121b16; --surface-hi: #19261f;
    --surface-hi2: #21352a; --primary: #5ce69b; --primary-c: #143d27;
    --on-primary-c: #9ef7c4; --outline: #32493c; --outline-soft: #24352b;
    --text: #e7f3ec; --muted: #9eb7a9; --spring: cubic-bezier(0.2, 1.25, 0.35, 1);
}
html, body, [class*="stApp"] {
    background: radial-gradient(1200px 600px at 20% -10%, #14261c 0%, #0b110e 55%) fixed !important;
    color: var(--text) !important;
    font-family: 'Plus Jakarta Sans', sans-serif !important;
}
.stApp > header { background: transparent !important; }
.hero {
    position: relative; overflow: hidden;
    background: linear-gradient(135deg, #16291e 0%, #0f1d16 55%, #1b3a28 100%);
    border: 1px solid var(--outline); border-radius: 32px;
    padding: 30px 34px; margin-bottom: 20px;
    box-shadow: 0 10px 40px rgba(0,0,0,0.35);
}
.hero h1 {
    margin: 10px 0 6px 0; font-size: 2rem; font-weight: 800;
    background: linear-gradient(90deg, #e7f3ec, #9ef7c4);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
}
.hero p { margin: 0; color: var(--muted); }
.badge {
    display: inline-block; background: var(--primary-c); color: var(--on-primary-c);
    border: 1px solid rgba(92,230,155,0.35); border-radius: 999px;
    padding: 5px 14px; font-size: 0.7rem; font-weight: 700;
    letter-spacing: 0.08em; text-transform: uppercase;
}
.kpi {
    background: linear-gradient(160deg, var(--surface-hi) 0%, var(--surface) 100%);
    border: 1px solid var(--outline); border-radius: 24px; padding: 18px 20px;
}
.kpi-num { font-size: 1.8rem; font-weight: 800; color: var(--primary); }
.kpi-lbl { font-size: 0.72rem; color: var(--muted); text-transform: uppercase; letter-spacing: 0.08em; margin-top: 4px; }
.bubble-u {
    background: linear-gradient(135deg, var(--primary-c), #1c5334);
    color: var(--on-primary-c); border: 1px solid rgba(92,230,155,0.35);
    border-radius: 24px 24px 8px 24px; padding: 14px 18px;
    margin: 10px 0 10px auto; max-width: 78%;
}
.bubble-b {
    background: linear-gradient(160deg, var(--surface-hi2), var(--surface-hi));
    color: var(--text); border: 1px solid var(--outline);
    border-radius: 24px 24px 24px 8px; padding: 16px 20px;
    margin: 10px auto 10px 0; max-width: 86%;
}
.meta { display: flex; justify-content: space-between; font-size: 0.7rem; color: var(--muted); margin-bottom: 6px; }
.chip {
    display: inline-block; margin-top: 10px; padding: 4px 12px;
    border-radius: 999px; background: rgba(92,230,155,0.12);
    border: 1px solid rgba(92,230,155,0.25); color: var(--primary);
    font-size: 0.7rem; font-weight: 600;
}
div.stButton > button {
    border-radius: 999px !important; border: 1px solid var(--outline) !important;
    background: var(--surface-hi) !important; color: var(--text) !important;
    font-weight: 600 !important; padding: 0.5rem 1.1rem !important;
}
div.stButton > button:hover {
    background: var(--primary-c) !important; border-color: var(--primary) !important;
}
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0f1d16, #0b110e) !important;
    border-right: 1px solid var(--outline);
}
</style>
"""
)

# ------------------------------------------------------------------ Gemini
@st.cache_resource(show_spinner=False)
def get_gemini_client():
    if not GEMINI_AVAILABLE:
        return None
    try:
        api_key = st.secrets.get("GEMINI_API_KEY")
        if not api_key:
            return None
        return genai.Client(api_key=api_key)
    except Exception:
        return None


def ask_gemini(client, question: str, context: str = "") -> str:
    if client is None:
        return ""
    prompt = question
    if context:
        prompt = (
            f"Here is relevant university information:\n{context}\n\n"
            f"Answer clearly and concisely: {question}"
        )
    try:
        response = client.models.generate_content(model="gemini-2.0-flash", contents=prompt)
        return response.text.strip()
    except Exception as e:
        return f"Gemini error: {e}"


# ------------------------------------------------------------------ helpers
GREETINGS = {"hi", "hello", "hey", "salam", "assalam", "assalamualaikum",
             "good morning", "good evening", "good afternoon", "yo", "hola"}

def is_greeting(text: str) -> bool:
    return text.strip().lower() in GREETINGS


@st.cache_resource(show_spinner=False)
def get_cached_kb(data_dir: str, sig: tuple):
    records = load_datasets(data_dir)
    vec, mat = build_kb_index(records)
    return vec, mat, records


def get_dir_signature(data_dir: str) -> tuple:
    files = list_txt_files(data_dir)
    return tuple((os.path.basename(p), os.path.getmtime(p)) for p in files)


def generate_fallback_answer(question: str, records: list[dict]) -> dict:
    """Return a helpful answer even when no confident match exists."""
    question_lower = question.lower()
    # Try keyword overlap with all records
    best_record = None
    best_overlap = 0
    for r in records:
        combined = (r["question"] + " " + r["answer"]).lower()
        overlap = sum(1 for word in question_lower.split() if len(word) > 3 and word in combined)
        if overlap > best_overlap:
            best_overlap = overlap
            best_record = r
    if best_record and best_overlap >= 1:
        return {
            "answer": best_record["answer"],
            "source": f"{best_record['file']} • {best_record['section']} (approx)",
            "score": 0.0,
        }
    topics = ", ".join(sorted({r["section"] for r in records}))
    return {
        "answer": (
            f"I'm not sure about **\"{question}\"**. You can try asking about:\n\n"
            f"**{topics}**"
        ),
        "source": "No Match",
        "score": 0.0,
    }


# ------------------------------------------------------------------ session state
if "messages" not in st.session_state:
    st.session_state.messages = [{
        "role": "assistant",
        "content": "Hi! I'm your university assistant. Pick a topic or type a question.",
        "source": "Knowledge Base",
        "score": 1.0,
        "time": datetime.now().strftime("%H:%M"),
    }]
if "quick_q" not in st.session_state:
    st.session_state.quick_q = None

sig = get_dir_signature(BASE_DIR)
vectorizer, matrix, records = get_cached_kb(BASE_DIR, sig)
txt_files = list_txt_files(BASE_DIR)
gemini_client = get_gemini_client()

# ------------------------------------------------------------------ PRESET QUESTIONS (sidebar + main)
PRESET_QUESTIONS = [
    ("📘 CGPA", "How is CGPA calculated?"),
    ("🎓 Admissions", "What are the admission eligibility requirements?"),
    ("💰 Scholarships", "What scholarships are available?"),
    ("🏠 Hostel", "Is hostel accommodation available?"),
    ("⚖️ Exam Rules", "What happens if a student is caught cheating in an exam?"),
    ("📚 Library", "What facilities are available in the library?"),
    ("📅 Semester Freeze", "How do I apply for a semester freeze?"),
    ("🧾 Fee Deadline", "What happens if I fail to pay fees on time?"),
]

# ------------------------------------------------------------------ sidebar
with st.sidebar:
    st.markdown("### ⚙️ Settings")
    threshold = st.slider("Similarity Threshold", 0.02, 0.40, 0.08, 0.02)
    show_score = st.toggle("Show similarity score", value=True)
    use_gemini = st.toggle(
        "Use Gemini refinement",
        value=gemini_client is not None,
        disabled=gemini_client is None,
    )
    if gemini_client is None:
        st.caption("⚠️ Add `GEMINI_API_KEY` to secrets to enable Gemini.")

    st.divider()
    st.markdown("### ⚡ Quick Questions")
    for label, question in PRESET_QUESTIONS:
        if st.button(label, key=f"sb_{label}", use_container_width=True):
            st.session_state.quick_q = question
            st.rerun()

    st.divider()
    st.markdown("### 📚 Dataset Files")
    for p in txt_files:
        st.code(os.path.basename(p), language="text")
    st.divider()
    if st.button("🧹 Clear Chat", use_container_width=True):
        st.session_state.messages = st.session_state.messages[:1]
        st.rerun()

# ------------------------------------------------------------------ hero
st.html(
    """
<div class="hero">
    <span class="badge">Material 3 Expressive • Streamlit</span>
    <h1>University Interactive Chatbot</h1>
    <p>Ask anything about admissions, academics, exams, scholarships, campus life, and university policies.</p>
</div>
"""
)

# ------------------------------------------------------------------ KPIs
c1, c2, c3, c4 = st.columns(4)
with c1:
    st.html(f'<div class="kpi"><div class="kpi-num">{len(txt_files)}</div><div class="kpi-lbl">Dataset Files</div></div>')
with c2:
    st.html(f'<div class="kpi"><div class="kpi-num">{len(records)}</div><div class="kpi-lbl">Q&A Entries</div></div>')
with c3:
    turns = len(st.session_state.messages) // 2
    st.html(f'<div class="kpi"><div class="kpi-num">{turns}</div><div class="kpi-lbl">Conversations</div></div>')
with c4:
    st.html(f'<div class="kpi"><div class="kpi-num">{threshold:.2f}</div><div class="kpi-lbl">Threshold</div></div>')

st.write("")
tab_chat, tab_data = st.tabs(["💬 Chatbot", "📝 Dataset Manager"])

# ============================================================== CHAT TAB
with tab_chat:
    # Preset chips always visible
    st.markdown("#### 💡 Try a topic")
    cols = st.columns(4)
    for i, (label, question) in enumerate(PRESET_QUESTIONS):
        with cols[i % 4]:
            if st.button(label, key=f"main_{label}", use_container_width=True):
                st.session_state.quick_q = question
                st.rerun()

    st.divider()

    # Chat history
    for m in st.session_state.messages:
        if m["role"] == "user":
            st.html(
                f'<div class="bubble-u"><div class="meta"><span>You</span>'
                f'<span>{m["time"]}</span></div><div>{m["content"]}</div></div>'
            )
        else:
            sc = f" • {m['score']:.2f}" if show_score and m.get("score") is not None else ""
            body = m["content"].replace("\n", "<br>")
            st.html(
                f'<div class="bubble-b"><div class="meta"><span>🤖 Bot</span>'
                f'<span>{m["time"]}</span></div><div>{body}</div>'
                f'<div class="chip">{m["source"]}{sc}</div></div>'
            )

    # Input
    typed = st.chat_input("Ask a university question…")
    active_q = typed or st.session_state.quick_q
    st.session_state.quick_q = None

    if active_q:
        ts = datetime.now().strftime("%H:%M")
        st.session_state.messages.append({"role": "user", "content": active_q, "time": ts})

        if is_greeting(active_q):
            res = {
                "answer": "Hello! 👋 Ask me about admissions, CGPA, exams, scholarships, hostel, or policies.",
                "source": "Greeting",
                "score": 1.0,
            }
        else:
            res = search_kb(active_q, vectorizer, matrix, records, threshold=threshold)

            # Fallback: if no confident match, try keyword overlap or Gemini
            if res["source"] == "No Match":
                if use_gemini and gemini_client is not None:
                    g = ask_gemini(gemini_client, active_q)
                    if g and not g.startswith("Gemini error"):
                        res = {"answer": g, "source": "Gemini", "score": 1.0}
                    else:
                        res = generate_fallback_answer(active_q, records)
                else:
                    res = generate_fallback_answer(active_q, records)

            # Optional Gemini polish even on match
            elif use_gemini and gemini_client is not None:
                g = ask_gemini(gemini_client, active_q, res["answer"])
                if g and not g.startswith("Gemini error"):
                    res = {"answer": g, "source": "Gemini + Knowledge Base", "score": res["score"]}

        st.session_state.messages.append({
            "role": "assistant",
            "content": res["answer"],
            "source": res["source"],
            "score": res["score"],
            "time": ts,
        })
        st.rerun()

# ============================================================== DATA TAB
with tab_data:
    st.markdown("#### Manage your knowledge base")
    existing = [os.path.basename(p) for p in txt_files]
    action = st.radio("Mode", ["Quick Add Q&A", "Edit Full TXT File", "New TXT File"], horizontal=True)

    if action == "Quick Add Q&A":
        target = st.selectbox("File", existing or ["custom_faq.txt"])
        q_in = st.text_input("Question")
        a_in = st.text_area("Answer", height=100)
        if st.button("Append Q&A", use_container_width=True):
            if q_in.strip() and a_in.strip():
                saved = append_qa_to_txt(BASE_DIR, target, q_in, a_in)
                st.cache_resource.clear()
                st.success(f"Added to `{saved}`.")
                st.rerun()
            else:
                st.warning("Enter both question and answer.")

    elif action == "Edit Full TXT File" and existing:
        chosen = st.selectbox("Select TXT File", existing, key="edit_sel")
        fpath = os.path.join(BASE_DIR, chosen)
        with open(fpath, "r", encoding="utf-8") as f:
            raw_content = f.read()
        edited = st.text_area("TXT Content", value=raw_content, height=320)
        col_a, col_b = st.columns(2)
        with col_a:
            if st.button("Save TXT File", use_container_width=True):
                save_txt_file(BASE_DIR, chosen, edited)
                st.cache_resource.clear()
                st.success(f"Saved `{chosen}`.")
                st.rerun()
        with col_b:
            st.download_button("Download TXT", data=edited, file_name=chosen,
                               mime="text/plain", use_container_width=True)
    else:
        fname_in = st.text_input("New filename (e.g. scholarships.txt)")
        sec_in = st.text_input("Section Title", value="University FAQ")
        body_in = st.text_area("TXT Body", value="Q: Sample question?\nA: Sample answer.", height=200)
        if st.button("Create TXT File", use_container_width=True):
            if fname_in.strip():
                saved = save_txt_file(BASE_DIR, fname_in, f"[TITLE: {sec_in.strip()}]\n\n{body_in.strip()}")
                st.cache_resource.clear()
                st.success(f"Created `{saved}`.")
                st.rerun()
            else:
                st.warning("Enter a filename.")
