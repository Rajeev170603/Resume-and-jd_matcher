import os
import re
import nltk
import streamlit as st
import streamlit.components.v1 as components
import pandas as pd

from nltk.stem import WordNetLemmatizer
from file_parser import read_text_from_file
from simple_matcher import extract_skills_from_text, normalize_token

CUSTOM_NLTK_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "..",
    ".venv",
    "nltk_data",
)
os.environ.setdefault("NLTK_DATA", CUSTOM_NLTK_PATH)
if CUSTOM_NLTK_PATH not in nltk.data.path:
    nltk.data.path.append(CUSTOM_NLTK_PATH)

punkt_folder = os.path.join(CUSTOM_NLTK_PATH, "tokenizers", "punkt")
if not os.path.exists(punkt_folder):
    try:
        nltk.download("punkt", download_dir=CUSTOM_NLTK_PATH)
    except:
        pass

lemmatizer = WordNetLemmatizer()

def extract_skills_from_jd(text: str) -> list:
    if not text:
        return []

    t = text.replace("•", "- ").replace("·", "- ")
    one_line = re.sub(r"\s+", " ", t)

    inline_patterns = [
        r"required technologies and skills[:\- ]+(.*?)(responsibilities|about|experience|duties|job description|$)",
        r"required skills[:\- ]+(.*?)(responsibilities|about|experience|duties|job description|$)",
        r"skills required[:\- ]+(.*?)(responsibilities|about|experience|duties|job description|$)",
        r"skills[:\- ]+(.*?)(responsibilities|about|experience|duties|job description|$)",
        r"technologies[:\- ]+(.*?)(responsibilities|about|experience|duties|job description|$)",
        r"tech stack[:\- ]+(.*?)(responsibilities|about|experience|duties|job description|$)",
    ]

    for pat in inline_patterns:
        m = re.search(pat, one_line, flags=re.IGNORECASE)
        if m:
            block = m.group(1).strip()
            parts = re.split(r"[-,/;|]", block)
            cleaned = []
            for p in parts:
                p = p.strip().lower()
                p = re.sub(r"[^a-z0-9\.\+\# ]", " ", p)
                p = re.sub(r"\s+", " ", p).strip()
                if p and len(p.split()) <= 4:
                    cleaned.append(p)
            return list(dict.fromkeys(cleaned))

    lines = t.splitlines()
    skills = []
    section = False

    for line in lines:
        low = line.lower().strip()

        if any(h in low for h in [
            "required skills", "required technologies", "skills required",
            "skills:", "skills -", "skills", "tech stack", "technical skills"
        ]):
            section = True
            continue

        if section and any(h in low for h in [
            "responsibilities", "experience", "about the role",
            "duties", "summary", "job description"
        ]):
            break

        if section:
            if low.startswith(("-", "*", "•")):
                skills.append(low.lstrip("-*• ").strip())
                continue

            if "," in low and len(low.split(",")) <= 12:
                skills.extend([p.strip() for p in low.split(",") if p.strip()])
                continue

            if low and len(low.split()) <= 4:
                skills.append(low)

    final = []
    for s in skills:
        s = re.sub(r"\(.*?\)", "", s)
        s = re.sub(r"[^a-z0-9\.\+\# ]", " ", s)
        s = re.sub(r"\s+", " ", s).strip()
        if s and len(s.split()) <= 4 and s not in final:
            final.append(s)

    return final

def calculate_match_scores(jd_text, resume_texts):
    jd_skills = [normalize_token(s) for s in extract_skills_from_jd(jd_text)]

    results = []
    for idx, (fname, raw) in enumerate(resume_texts.items()):
        found, missing, pct = extract_skills_from_text(raw, jd_skills)
        results.append({
            "S.No": idx + 1,
            "filename": fname,
            "match_pct": pct,
            "matched": found,
            "missing": missing
        })

    df = pd.DataFrame(results).sort_values("match_pct", ascending=False).reset_index(drop=True)
    df["S.No"] = df.index + 1
    return df

def score_badge(score):
    s = float(score)
    if s >= 70:
        bg, fg = "#a7f3d0", "#064e3b"
    elif s >= 40:
        bg, fg = "#fef3c7", "#92400e"
    else:
        bg, fg = "#fecaca", "#7f1d1d"

    return f"<span style='background:{bg};color:{fg};padding:6px 12px;border-radius:999px;font-weight:700;'>MATCH {int(s)}%</span>"

def render_header():
    st.markdown(
        "<h1 style='text-align:center;'>VRM – AI JD & Resume Matcher</h1>"
        "<p style='text-align:center;color:#6b7280;'>Skill-based accurate matching</p>",
        unsafe_allow_html=True
    )

def go_home():
    st.session_state.clear()
    st.session_state["view"] = "upload"
    st.rerun()

def run_app():
    st.set_page_config(page_title="AI JD Matcher", layout="wide")
    render_header()

    if "view" not in st.session_state:
        st.session_state["view"] = "upload"

    if st.session_state["view"] == "upload":
        st.write("---")
        c1, c2 = st.columns(2)
        with c1:
            jd_file = st.file_uploader("Upload Job Description", type=["pdf", "docx", "txt"])
        with c2:
            resumes = st.file_uploader(
                "Upload Resumes",
                type=["pdf", "docx", "txt", "png", "jpg", "jpeg"],
                accept_multiple_files=True
            )

        st.write("")

        left, center, right = st.columns([3, 2, 3])
        with center:
            run_btn = st.button("Start Matching", use_container_width=True)

        if run_btn:

            if not jd_file or not resumes:
                st.warning("Upload JD and at least one resume.")
                return

            jd_text = read_text_from_file(jd_file)
            resume_texts = {f.name: read_text_from_file(f) for f in resumes}

            st.session_state["results_df"] = calculate_match_scores(jd_text, resume_texts)
            st.session_state["view"] = "results"
            st.rerun()

    else:
        df = st.session_state["results_df"]

        right = st.columns([8,2])[1]
        with right:
            if st.button("Back to Home"):
                go_home()

        st.markdown(
            f"<div style='padding:14px;border-radius:10px;background:linear-gradient(90deg,#0ea5a4,#34d399);color:white;font-weight:700;'>"
            f"✅ Matching Complete — {len(df)} result(s)</div>",
            unsafe_allow_html=True
        )

        table_html = """
        <table style="width:100%;border-collapse:collapse;margin-top:16px;">
            <tr style="background:#e5e7eb;">
                <th style="padding:12px;vertical-align:middle;text-align:center;">S.No</th>
                <th style="padding:12px;vertical-align:middle;text-align:left;">Filename</th>
                <th style="padding:12px;vertical-align:middle;text-align:center;">Match</th>
            </tr>
        """
        for _, r in df.iterrows():
            table_html += f"""
            <tr style="background:#f9fafb;">
                <td style="padding:12px;vertical-align:middle;text-align:center;">{r['S.No']}</td>
                <td style="padding:12px;vertical-align:middle;font-weight:600;">{r['filename']}</td>
                <td style="padding:12px;vertical-align:middle;text-align:center;">{score_badge(r['match_pct'])}</td>
            </tr>
            """
        table_html += "</table>"

        components.html(table_html, height=180)

        st.markdown("<h3 style='margin-top:22px;color:#16a34a;font-weight:700;'>Resume Analysis</h3>", unsafe_allow_html=True)

        for _, r in df.iterrows():
            matched = "".join(f"<li>{x}</li>" for x in r["matched"]) or "<li>—</li>"
            missing = "".join(f"<li>{x}</li>" for x in r["missing"]) or "<li>—</li>"

            components.html(
                f"""
                <div style="padding:18px;border:1px solid #e5e7eb;border-radius:10px;margin-bottom:18px;">
                    <div style="display:flex;justify-content:space-between;">
                        <div style="font-weight:700;">{r['S.No']}. {r['filename']}</div>
                        {score_badge(r['match_pct'])}
                    </div>
                    <div style="margin-top:12px;">
                        <div style="color:#059669;font-weight:700;">Matched Skills</div>
                        <ul>{matched}</ul>
                        <div style="color:#dc2626;font-weight:700;">Missing Skills</div>
                        <ul>{missing}</ul>
                    </div>
                </div>
                """,
                height=220 + 22 * (len(r["matched"]) + len(r["missing"]))
            )

if __name__ == "__main__":
    run_app()
