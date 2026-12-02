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

# ------------------------------------------------------------------ CSS (keep your original styles, omitted here)
st.html(
    """
<style>
/* Paste the complete CSS you already have here, unchanged */
</style>
"""
)

# ------------------------------------------------------------------ Gemini client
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
            f"Here is some relevant university information:\n{context}\n\n"
            f"Based on the above information, answer this question clearly and concisely: {question}"
        )
    try:
        response = client.models.generate_content(
            model="gemini-2.0-flash",
            contents=prompt,
        )
        return response.text.strip()
    except Exception as e:
        return f"Gemini error: {e}"


# ------------------------------------------------------------------ greeting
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
gemini_client = get_gemini_client()

# ------------------------------------------------------------------ sidebar
with st.sidebar:
    st.markdown("### ⚙️ Settings")
    threshold = st.slider("Similarity Threshold", 0.02, 0.40, 0.08, 0.02)
    show_score = st.toggle("Show similarity score", value=True)
    use_gemini = st.toggle(
        "Use Gemini refinement",
        value=gemini_client is not None,
        help="When enabled, Gemini will polish answers when retrieval confidence is low.",
        disabled=gemini_client is None,
    )
    if gemini_client is None:
        st.caption("⚠️ Gemini not configured. Add `GEMINI_API_KEY` to secrets.")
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
    # ---------- Preset questions (pills) ----------
    PRESET_QUESTIONS = {
        ":blue[:material/help:] CGPA calculation": "How is CGPA calculated?",
        ":green[:material/school:] Admission requirements": "What are the admission eligibility requirements?",
        ":orange[:material/payments:] Scholarship options": "What scholarships are available?",
        ":violet[:material/home:] Hostel facilities": "Is hostel accommodation available?",
        ":red[:material/gavel:] Exam rules": "What happens if a student is caught cheating in an exam?",
        ":gray[:material/library_books:] Library facilities": "What facilities are available in the library?",
    }

    # Show only when no user message yet
    has_user_message = any(m["role"] == "user" for m in st.session_state.messages)
    if not has_user_message:
        selected_pill = st.pills(
            "Try asking:",
            list(PRESET_QUESTIONS.keys()),
            label_visibility="collapsed",
        )
        if selected_pill:
            st.session_state.quick_q = PRESET_QUESTIONS[selected_pill]
            st.rerun()

    st.divider()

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

    typed = st.chat_input("Ask a university question…")
    active_q = typed or st.session_state.quick_q
    st.session_state.quick_q = None

    if active_q:
        ts = datetime.now().strftime("%H:%M")
        st.session_state.messages.append({"role": "user", "content": active_q, "time": ts})

        # -------- greeting --------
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
            # -------- retrieval --------
            res = search_kb(active_q, vectorizer, matrix, records, threshold=threshold)

            # -------- optional Gemini refinement --------
            if use_gemini and gemini_client is not None:
                context = ""
                if res["source"] != "No Match":
                    # Use retrieved answer as context
                    context = res["answer"]
                gemini_answer = ask_gemini(gemini_client, active_q, context)
                if gemini_answer:
                    res = {
                        "answer": gemini_answer,
                        "source": "Gemini + Knowledge Base" if context else "Gemini",
                        "score": res["score"] if res["source"] != "No Match" else 1.0,
                    }
                elif res["source"] == "No Match":
                    # Gemini failed and no retrieval match
                    res["source"] = "No Match (Gemini unavailable)"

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
