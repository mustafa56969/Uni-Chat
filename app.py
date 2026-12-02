import os
from datetime import datetime
import streamlit as st

from loader import append_qa_to_txt, list_txt_files, load_datasets, save_txt_file
from retriever import build_kb_index, search_kb

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

st.set_page_config(
    page_title="University Chatbot • M3E",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ------------------------------------------------------------------ CSS (wrapped in <style>)
st.html(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

:root {
    --bg: #0b110e;
    --surface: #121b16;
    --surface-hi: #19261f;
    --surface-hi2: #21352a;
    --primary: #5ce69b;
    --primary-c: #143d27;
    --on-primary-c: #9ef7c4;
    --outline: #32493c;
    --outline-soft: #24352b;
    --text: #e7f3ec;
    --muted: #9eb7a9;
    --error: #ff8a8a;
    --spring: cubic-bezier(0.2, 1.25, 0.35, 1);
}

html, body, [class*="stApp"] {
    background: radial-gradient(1200px 600px at 20% -10%, #14261c 0%, #0b110e 55%) fixed !important;
    color: var(--text) !important;
    font-family: 'Plus Jakarta Sans', sans-serif !important;
}

.stApp > header { background: transparent !important; }

/* ---------- HERO ---------- */
.hero {
    position: relative;
    overflow: hidden;
    background: linear-gradient(135deg, #16291e 0%, #0f1d16 55%, #1b3a28 100%);
    border: 1px solid var(--outline);
    border-radius: 32px;
    padding: 30px 34px;
    margin-bottom: 20px;
    transition: transform 0.35s var(--spring), border-color 0.25s ease, box-shadow 0.3s ease;
    box-shadow: 0 10px 40px rgba(0,0,0,0.35);
}
.hero::before {
    content: "";
    position: absolute;
    top: -60px; right: -60px;
    width: 220px; height: 220px;
    background: radial-gradient(circle, rgba(92,230,155,0.22), transparent 70%);
    border-radius: 50%;
}
.hero:hover {
    transform: translateY(-3px);
    border-color: var(--primary);
    box-shadow: 0 16px 50px rgba(92,230,155,0.15);
}
.hero h1 {
    margin: 10px 0 6px 0;
    font-size: 2rem;
    font-weight: 800;
    letter-spacing: -0.02em;
    background: linear-gradient(90deg, #e7f3ec, #9ef7c4);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}
.hero p { margin: 0; color: var(--muted); font-size: 0.95rem; }

.badge {
    display: inline-block;
    background: var(--primary-c);
    color: var(--on-primary-c);
    border: 1px solid rgba(92,230,155,0.35);
    border-radius: 999px;
    padding: 5px 14px;
    font-size: 0.7rem;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
}

/* ---------- KPI CARDS ---------- */
.kpi {
    background: linear-gradient(160deg, var(--surface-hi) 0%, var(--surface) 100%);
    border: 1px solid var(--outline);
    border-radius: 24px;
    padding: 18px 20px;
    transition: transform 0.3s var(--spring), border-color 0.2s ease;
}
.kpi:hover { transform: translateY(-2px) scale(1.01); border-color: var(--primary); }
.kpi-num { font-size: 1.8rem; font-weight: 800; color: var(--primary); line-height: 1.1; }
.kpi-lbl { font-size: 0.72rem; color: var(--muted); text-transform: uppercase; letter-spacing: 0.08em; margin-top: 4px; }

/* ---------- CHAT BUBBLES ---------- */
.bubble-u {
    background: linear-gradient(135deg, var(--primary-c), #1c5334);
    color: var(--on-primary-c);
    border: 1px solid rgba(92,230,155,0.35);
    border-radius: 24px 24px 8px 24px;
    padding: 14px 18px;
    margin: 10px 0 10px auto;
    max-width: 78%;
    box-shadow: 0 6px 18px rgba(0,0,0,0.25);
    animation: popIn 0.35s var(--spring);
}
.bubble-b {
    background: linear-gradient(160deg, var(--surface-hi2), var(--surface-hi));
    color: var(--text);
    border: 1px solid var(--outline);
    border-radius: 24px 24px 24px 8px;
    padding: 16px 20px;
    margin: 10px auto 10px 0;
    max-width: 86%;
    box-shadow: 0 6px 18px rgba(0,0,0,0.25);
    animation: popIn 0.35s var(--spring);
}
@keyframes popIn {
    from { opacity: 0; transform: translateY(8px) scale(0.98); }
    to   { opacity: 1; transform: translateY(0) scale(1); }
}
.meta {
    display: flex; justify-content: space-between;
    font-size: 0.7rem; color: var(--muted);
    margin-bottom: 6px; letter-spacing: 0.04em;
}
.chip {
    display: inline-block;
    margin-top: 10px;
    padding: 4px 12px;
    border-radius: 999px;
    background: rgba(92,230,155,0.12);
    border: 1px solid rgba(92,230,155,0.25);
    color: var(--primary);
    font-size: 0.7rem;
    font-weight: 600;
}

/* ---------- BUTTONS ---------- */
div.stButton > button {
    border-radius: 999px !important;
    border: 1px solid var(--outline) !important;
    background: var(--surface-hi) !important;
    color: var(--text) !important;
    font-weight: 600 !important;
    padding: 0.5rem 1.1rem !important;
    transition: transform 0.25s var(--spring), background 0.2s ease, border-color 0.2s ease !important;
}
div.stButton > button:hover {
    transform: scale(1.04) !important;
    background: var(--primary-c) !important;
    border-color: var(--primary) !important;
    color: var(--on-primary-c) !important;
}
div.stButton > button:active { transform: scale(0.97) !important; }

/* ---------- TABS ---------- */
button[data-baseweb="tab"] {
    border-radius: 999px !important;
    padding: 0.5rem 1.2rem !important;
    font-weight: 700 !important;
    color: var(--muted) !important;
    transition: all 0.25s var(--spring) !important;
}
button[data-baseweb="tab"][aria-selected="true"] {
    background: var(--primary-c) !important;
    color: var(--on-primary-c) !important;
}

/* ---------- INPUTS ---------- */
div[data-baseweb="input"] input,
div[data-baseweb="textarea"] textarea,
div[data-baseweb="select"] {
    background: var(--surface-hi) !important;
    border-radius: 16px !important;
    color: var(--text) !important;
    border-color: var(--outline) !important;
}
div[data-baseweb="input"] input:focus,
div[data-baseweb="textarea"] textarea:focus {
    border-color: var(--primary) !important;
    box-shadow: 0 0 0 2px rgba(92,230,155,0.25) !important;
}

/* ---------- SIDEBAR ---------- */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0f1d16, #0b110e) !important;
    border-right: 1px solid var(--outline);
}
section[data-testid="stSidebar"] .stCode {
    background: var(--surface-hi) !important;
    border-radius: 10px !important;
}

/* ---------- CHAT INPUT ---------- */
div[data-testid="stChatInput"] {
    background: var(--surface-hi) !important;
    border: 1px solid var(--outline) !important;
    border-radius: 999px !important;
    padding: 4px 8px !important;
}
div[data-testid="stChatInput"] textarea { color: var(--text) !important; }

/* ---------- SLIDER / TOGGLE ---------- */
div[data-testid="stSlider"] label,
div[data-testid="stToggle"] label { color: var(--muted) !important; }

hr { border-color: var(--outline-soft) !important; }
</style>
"""
)

# ------------------------------------------------------------------ greeting handling
GREETINGS = {
    "hi", "hello", "hey", "salam", "assalam", "assalamualaikum",
    "good morning", "good evening", "good afternoon", "yo", "hola",
}

def is_greeting(text: str) -> bool:
    return text.strip().lower() in GREETINGS


# ------------------------------------------------------------------ cache
@st.cache_resource(show_spinner=False)
def get_cached_kb(data_dir: str, sig: tuple):
    records = load_datasets(data_dir)
    vec, mat = build_kb_index(records)
    return vec, mat, records


def get_dir_signature(data_dir: str) -> tuple:
    files = list_txt_files(data_dir)
    return tuple((os.path.basename(p), os.path.getmtime(p)) for p in files)


# ------------------------------------------------------------------ session
if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "assistant",
            "content": "Hi! I'm your university assistant. Ask me about admissions, CGPA, exams, scholarships, campus life, or policies.",
            "source": "Knowledge Base",
            "score": 1.0,
            "time": datetime.now().strftime("%H:%M"),
        }
    ]
if "quick_q" not in st.session_state:
    st.session_state.quick_q = None

sig = get_dir_signature(BASE_DIR)
vectorizer, matrix, records = get_cached_kb(BASE_DIR, sig)
txt_files = list_txt_files(BASE_DIR)

# ------------------------------------------------------------------ sidebar
with st.sidebar:
    st.markdown("### ⚙️ Settings")
    threshold = st.slider("Similarity Threshold", 0.02, 0.40, 0.08, 0.02,
                          help="Lower = more lenient matching, higher = stricter.")
    show_score = st.toggle("Show similarity score", value=True)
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

# ------------------------------------------------------------------ tabs
tab_chat, tab_data = st.tabs(["💬 Chatbot", "📝 Dataset Manager"])

# ============================================================== CHAT TAB
with tab_chat:
    st.markdown("#### ✨ Quick questions")
    b_cols = st.columns(4)
    starters = [
        "How is CGPA calculated?",
        "Scholarship options?",
        "Hostel facilities?",
        "Exam rules & cheating?",
    ]
    for idx, text in enumerate(starters):
        with b_cols[idx]:
            if st.button(text, key=f"st_{idx}", use_container_width=True):
                st.session_state.quick_q = text

    st.divider()

    for m in st.session_state.messages:
        if m["role"] == "user":
            st.html(
                f'<div class="bubble-u"><div class="meta"><span>You</span>'
                f'<span>{m["time"]}</span></div><div>{m["content"]}</div></div>'
            )
        else:
            sc = f" • {m['score']:.2f}" if show_score else ""
            body = m["content"].replace("\n", "<br>")
            st.html(
                f'<div class="bubble-b"><div class="meta"><span>🤖 Bot</span>'
                f'<span>{m["time"]}</span></div><div>{body}</div>'
                f'<div class="chip">{m["source"]}{sc}</div></div>'
            )

    typed = st.chat_input("Ask a university question…")
    active_q = typed or st.session_state.quick_q
    st.session_state.quick_q = None

    if active_q:
        ts = datetime.now().strftime("%H:%M")
        st.session_state.messages.append({"role": "user", "content": active_q, "time": ts})

        if is_greeting(active_q):
            res = {
                "answer": (
                    "Hello! 👋 I can help you with admissions, CGPA, exams, "
                    "scholarships, campus life, hostel, and university policies. "
                    "What would you like to know?"
                ),
                "source": "Greeting",
                "score": 1.0,
            }
        else:
            res = search_kb(active_q, vectorizer, matrix, records, threshold=threshold)

        st.session_state.messages.append(
            {
                "role": "assistant",
                "content": res["answer"],
                "source": res["source"],
                "score": res["score"],
                "time": ts,
            }
        )
        st.rerun()

# ============================================================== DATA TAB
with tab_data:
    st.markdown("#### Manage your knowledge base")
    existing = [os.path.basename(p) for p in txt_files]
    action = st.radio(
        "Mode",
        ["Quick Add Q&A", "Edit Full TXT File", "New TXT File"],
        horizontal=True,
    )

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
            st.download_button(
                "Download TXT",
                data=edited,
                file_name=chosen,
                mime="text/plain",
                use_container_width=True,
            )

    else:
        fname_in = st.text_input("New filename (e.g. scholarships.txt)")
        sec_in = st.text_input("Section Title", value="University FAQ")
        body_in = st.text_area(
            "TXT Body",
            value="Q: Sample question?\nA: Sample answer.",
            height=200,
        )
        if st.button("Create TXT File", use_container_width=True):
            if fname_in.strip():
                saved = save_txt_file(
                    BASE_DIR,
                    fname_in,
                    f"[TITLE: {sec_in.strip()}]\n\n{body_in.strip()}",
                )
                st.cache_resource.clear()
                st.success(f"Created `{saved}`.")
                st.rerun()
            else:
                st.warning("Enter a filename.")
