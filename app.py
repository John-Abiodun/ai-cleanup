import json
import random
import re
from datetime import datetime, timezone

import streamlit as st
from transformers import pipeline

MODEL_ID = "google/flan-t5-base"
MAX_CHARS = 1800
CHUNK_CHARS = 520

SAMPLE_DRAFTS = [
    (
        "In conclusion, it is important to note that our platform delves into a tapestry "
        "of innovative solutions—leveraging synergy to unlock seamless outcomes across "
        "every stakeholder touchpoint."
    ),
    (
        "Moving forward, I wanted to circle back regarding the Q4 deliverables. "
        "At the end of the day, we need to ensure alignment before we double-click "
        "on the final roadmap."
    ),
    (
        "This cutting-edge framework is a game-changer—it revolutionizes how teams "
        "collaborate—by empowering users to effortlessly streamline their workflows "
        "in today's fast-paced digital landscape."
    ),
    (
        "Please find attached the revised proposal. It is worth noting that the "
        "revised figures reflect a paradigm shift in our cost structure—optimizing "
        "value while maintaining holistic rigor."
    ),
    (
        "Furthermore, it should be emphasized that our holistic ecosystem fosters "
        "unprecedented engagement—driving measurable impact across every channel."
    ),
]

CLICHE_REPLACEMENTS = [
    (r"\bIn conclusion,?\s*", ""),
    (r"\bIt is important to note that\s+", ""),
    (r"\bIt is worth noting that\s+", ""),
    (r"\bIt should be emphasized that\s+", ""),
    (r"\bAt the end of the day,?\s*", ""),
    (r"\bMoving forward,?\s*", ""),
    (r"\bFurthermore,?\s*", ""),
    (r"\bdelve into\b", "examine"),
    (r"\bdelves into\b", "examines"),
    (r"\btapestry\b", "mix"),
    (r"\bleveraging\b", "using"),
    (r"\bleverage\b", "use"),
    (r"\bgame-changer\b", "major shift"),
    (r"\bseamlessly?\b", ""),
    (r"\bholistic\b", "complete"),
    (r"\bparadigm shift\b", "big change"),
]

st.set_page_config(
    page_title="Copy Polish · Ahuvbethel",
    page_icon="·",
    layout="centered",
)

st.markdown(
    """
    <style>
      @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&display=swap');

      html, body, [class*="css"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
      }

      .stApp {
        background: #F6F5F1;
        color: #141413;
      }

      .block-container {
        max-width: 720px;
        padding-top: 3.2rem;
        padding-bottom: 4rem;
      }

      .brand {
        font-size: 0.75rem;
        letter-spacing: 0.14em;
        text-transform: uppercase;
        color: #6B6A65;
        margin-bottom: 0.45rem;
      }

      h1 {
        font-size: 2rem !important;
        font-weight: 600 !important;
        letter-spacing: -0.025em !important;
        margin-bottom: 0.35rem !important;
        color: #141413 !important;
      }

      .lead {
        font-size: 1rem;
        color: #575652;
        margin-bottom: 1.75rem;
        line-height: 1.5;
      }

      .stTextArea textarea {
        background: #FFFFFF !important;
        border: 1px solid #DCDAD2 !important;
        border-radius: 12px !important;
        padding: 1rem !important;
        font-size: 0.98rem !important;
        line-height: 1.6 !important;
        color: #141413 !important;
      }

      .stTextArea textarea:focus {
        border-color: #141413 !important;
        box-shadow: none !important;
      }

      .stButton > button[kind="primary"] {
        background: #141413 !important;
        color: #F6F5F1 !important;
        border: none !important;
        border-radius: 10px !important;
        padding: 0.65rem 1.35rem !important;
        font-weight: 500 !important;
      }

      .result-card {
        margin-top: 1.4rem;
        padding: 1.35rem 1.45rem;
        border-radius: 12px;
        background: #FFFFFF;
        border: 1px solid #DCDAD2;
        border-left: 4px solid #141413;
      }

      .result-meta {
        font-size: 0.85rem;
        color: #6B6A65;
        margin-bottom: 0.75rem;
      }

      .result-copy {
        font-size: 1rem;
        line-height: 1.65;
        color: #141413;
        white-space: pre-wrap;
        margin: 0;
      }

      .footer-note {
        margin-top: 2.75rem;
        font-size: 0.8rem;
        color: #7A7872;
      }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_resource(show_spinner=False)
def load_rewriter():
    return pipeline("text2text-generation", model=MODEL_ID)


def _build_deck(exclude: str | None = None) -> list[str]:
    deck = SAMPLE_DRAFTS.copy()
    random.shuffle(deck)
    if exclude and len(deck) > 1 and deck[-1] == exclude:
        deck[0], deck[-1] = deck[-1], deck[0]
    return deck


def init_state() -> None:
    st.session_state.setdefault("draft", "")
    st.session_state.setdefault("last_sample", None)
    st.session_state.setdefault("auto_polish", True)
    st.session_state.setdefault("trigger_polish", False)
    if "sample_deck" not in st.session_state:
        st.session_state["sample_deck"] = _build_deck()


def draw_next_sample() -> None:
    deck = st.session_state["sample_deck"]
    last = st.session_state["last_sample"]
    if not deck:
        deck = _build_deck(exclude=last)

    sample = deck.pop()
    if sample == last and len(SAMPLE_DRAFTS) > 1:
        sample = random.choice([s for s in SAMPLE_DRAFTS if s != last])

    st.session_state["sample_deck"] = deck
    st.session_state["last_sample"] = sample
    st.session_state["pending_draft"] = sample
    if st.session_state.get("auto_polish", True):
        st.session_state["trigger_polish"] = True


def clear_draft() -> None:
    st.session_state["pending_draft"] = ""
    st.session_state["trigger_polish"] = False


def clean_punctuation(text: str) -> tuple[str, int]:
    changes = 0
    out = text

    em_matches = len(re.findall(r"\s*[—–]\s*", out))
    if em_matches:
        out = re.sub(r"\s*[—–]\s*", ", ", out)
        changes += em_matches

    for pattern, repl in CLICHE_REPLACEMENTS:
        out, n = re.subn(pattern, repl, out, flags=re.IGNORECASE)
        changes += n

    out = re.sub(r"[ \t]+", " ", out)
    out = re.sub(r"\s+([.,!?;:])", r"\1", out)
    out = re.sub(r",\s*,+", ", ", out)
    out = re.sub(r"\n{3,}", "\n\n", out)
    return out.strip(), changes


def chunk_paragraphs(text: str) -> list[str]:
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks, current = [], ""
    for para in paragraphs:
        candidate = f"{current}\n\n{para}".strip() if current else para
        if len(candidate) <= CHUNK_CHARS:
            current = candidate
        else:
            if current:
                chunks.append(current)
            current = para[:CHUNK_CHARS]
    if current:
        chunks.append(current)
    return chunks


def rewrite_text(text: str, style: str) -> tuple[str, int]:
    cleaned, rule_hits = clean_punctuation(text)
    if style == "Light cleanup":
        return cleaned, rule_hits

    rewriter = load_rewriter()
    instruction = (
        "Rewrite clearly and naturally without buzzwords: "
        if style == "Natural"
        else "Tighten into direct, plain prose: "
    )
    parts = []
    for chunk in chunk_paragraphs(cleaned):
        output = rewriter(
            f"{instruction}{chunk}",
            max_new_tokens=220,
            do_sample=False,
        )[0]["generated_text"].strip()
        parts.append(output or chunk)

    final_text, post_hits = clean_punctuation("\n\n".join(parts))
    return final_text, rule_hits + post_hits


init_state()
if "pending_draft" in st.session_state:
    st.session_state["draft"] = st.session_state.pop("pending_draft")

st.markdown('<div class="brand">Ahuvbethel</div>', unsafe_allow_html=True)
st.title("Copy Polish")
st.markdown(
    '<p class="lead">Remove em-dash habits, filler phrasing, and stiff AI cadence while keeping your meaning intact.</p>',
    unsafe_allow_html=True,
)

st.text_area(
    "Draft",
    key="draft",
    height=165,
    max_chars=MAX_CHARS,
    label_visibility="collapsed",
    placeholder="Paste a draft to clean up…",
)

c_run, c_sample, c_clear, c_style = st.columns([1.3, 1.15, 0.8, 1.25], vertical_alignment="center")
manual_run = c_run.button("Polish draft", type="primary", use_container_width=True)
c_sample.button("Try sample", use_container_width=True, on_click=draw_next_sample)
c_clear.button("Clear", use_container_width=True, on_click=clear_draft)
style = c_style.selectbox(
    "Style",
    ["Natural", "Concise", "Light cleanup"],
    label_visibility="collapsed",
)

st.checkbox("Auto-polish when loading a sample", key="auto_polish")

should_run = manual_run or st.session_state.pop("trigger_polish", False)

if should_run:
    source = st.session_state["draft"].strip()
    if not source:
        st.caption("Paste text or load a sample first.")
    else:
        try:
            with st.spinner("Polishing…"):
                polished, edits = rewrite_text(source, style)

            before_words = len(source.split())
            after_words = len(polished.split())
            delta = after_words - before_words
            delta_label = f"{delta:+d} words" if delta != 0 else "same length"

            st.markdown(
                f"""
                <div class="result-card">
                  <div class="result-meta">{style} · {after_words} words ({delta_label}) · {edits} pattern edits</div>
                  <p class="result-copy">{polished}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

            report = {
                "polished_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "style": style,
                "original_words": before_words,
                "polished_words": after_words,
                "pattern_edits": edits,
                "model": MODEL_ID,
                "output": polished,
            }

            with st.expander("Copy & export"):
                st.code(polished, language=None)
                st.download_button(
                    "Download JSON",
                    data=json.dumps(report, indent=2),
                    file_name="copy-polish-output.json",
                    mime="application/json",
                )
                st.caption("Original")
                st.write(source)
        except Exception:
            st.error("Unable to polish this draft right now. Please try again.")

st.markdown(
    '<p class="footer-note">Review factual claims and names after rewriting. Model: google/flan-t5-base.</p>',
    unsafe_allow_html=True,
)
