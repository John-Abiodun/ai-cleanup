import re
import streamlit as st
from transformers import pipeline

st.set_page_config(page_title="AI Text Cleanup", page_icon="✍️")
st.title("AI Text Cleanup / Humanizer")
st.write("Paste AI-generated text to clean formatting giveaways and rewrite in a more natural tone.")

@st.cache_resource
def load_rewriter():
    return pipeline("text2text-generation", model="google/flan-t5-base")

def rule_cleanup(text: str) -> str:
    cleaned = text.replace("\u2014", ", ").replace("\u2013", "-")
    cleaned = re.sub(r"[ \t]+", " ", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    replacements = {
        r"\bIn conclusion,?\s*": "",
        r"\bIt is important to note that\s+": "",
        r"\bdelve into\b": "examine",
        r"\btapestry\b": "mix",
    }
    for pattern, repl in replacements.items():
        cleaned = re.sub(pattern, repl, cleaned, flags=re.IGNORECASE)
    return cleaned.strip()

def split_chunks(text: str, max_chars: int = 500):
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks, current = [], ""
    for p in paragraphs:
        candidate = f"{current}\n\n{p}".strip() if current else p
        if len(candidate) <= max_chars:
            current = candidate
        else:
            if current:
                chunks.append(current)
            current = p[:max_chars]
    if current:
        chunks.append(current)
    return chunks

rewriter = load_rewriter()
raw_text = st.text_area("Paste AI-generated text", height=180)
mode = st.selectbox("Cleanup intensity", ["Light cleanup (rules only)", "Balanced rewrite", "Stronger rewrite"])

if st.button("Clean Text"):
    if not raw_text.strip():
        st.warning("Paste some text first.")
    else:
        ruled = rule_cleanup(raw_text)
        if mode == "Light cleanup (rules only)":
            final_text = ruled
        else:
            instruction = (
                "Rewrite this passage in clear, plain, natural prose without hype: "
                if mode == "Balanced rewrite"
                else "Rewrite this passage to sound direct, conversational, and concise: "
            )
            outputs = []
            with st.spinner("Cleaning text..."):
                for chunk in split_chunks(ruled):
                    out = rewriter(f"{instruction}{chunk}", max_new_tokens=220, do_sample=False)[0]["generated_text"]
                    outputs.append(out.strip())
            final_text = "\n\n".join(outputs)

        col1, col2 = st.columns(2)
        with col1:
            st.subheader("Before")
            st.write(raw_text)
        with col2:
            st.subheader("Cleaned")
            st.write(final_text)
        st.caption(f"Word count: {len(raw_text.split())} → {len(final_text.split())}")
