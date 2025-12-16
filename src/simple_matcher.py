import re
from typing import List, Tuple
from collections import Counter
import nltk
from nltk.stem import WordNetLemmatizer

nltk.download("wordnet", quiet=True)
nltk.download("omw-1.4", quiet=True)

lemmatizer = WordNetLemmatizer()

SYNONYMS = {
    "reactjs": ["react", "react.js"],
    "nodejs": ["node", "node.js", "nodejs"],
    "javascript": ["js", "javascript"],
    "machine learning": ["ml", "machine-learning", "machinelearning"],
    "deep learning": ["deep-learning", "deeplearning"],
    "aws": ["amazon web services", "amazonwebservices"],
    "dynamodb": ["dynamo db", "dynamo-db", "dynamodb"],
    "image classification": ["image-classification", "imageclassification"],
    "iot": ["internet of things", "iot"],
    "biometric": ["biometrics"]
}

def normalize_token(s: str) -> str:
    s = (s or "").lower().strip()
    s = re.sub(r"[^\w\s\+#]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    tokens = [lemmatizer.lemmatize(t) for t in s.split()]
    return " ".join(tokens)

def expand_skill_variants(skill: str) -> List[str]:
    base = normalize_token(skill)
    out = {base}
    for k, vals in SYNONYMS.items():
        nk = normalize_token(k)
        if nk == base or nk in base or base in nk:
            out.add(nk)
            for v in vals:
                out.add(normalize_token(v))
    for k, vals in SYNONYMS.items():
        for v in vals:
            if normalize_token(v) == base:
                out.add(normalize_token(k))
    return list(out)

def extract_skills_from_text(text: str, jd_skill_list: List[str]) -> Tuple[List[str], List[str], float]:
    if not jd_skill_list:
        return [], [], 0.0
    text_norm = normalize_token(text or "")
    token_set = set(text_norm.split())
    found = set()
    jd_norm = [normalize_token(s) for s in jd_skill_list]
    for idx, skill in enumerate(jd_skill_list):
        variants = expand_skill_variants(skill)
        matched = False
        for v in variants:
            if v and v in text_norm:
                matched = True
                break
            parts = v.split()
            if parts and all(p in token_set for p in parts):
                matched = True
                break
        if matched:
            found.add(normalize_token(skill))
    missing = [s for s in jd_norm if s not in found]
    score = round((len(found) / len(jd_norm) * 100) if jd_norm else 0.0, 1)
    return sorted(list(found)), missing, score

def compute_match(jd_skills: List[str], resume_skills: List[str]) -> dict:
    jd_norm = [normalize_token(s) for s in (jd_skills or [])]
    res_norm = [normalize_token(s) for s in (resume_skills or [])]
    matched = sorted(list(set(jd_norm) & set(res_norm)))
    missing = sorted(list(set(jd_norm) - set(res_norm)))
    extra = sorted(list(set(res_norm) - set(jd_norm)))
    pct = round((len(matched) / len(jd_norm) * 100) if jd_norm else 0.0, 1)
    return {"match_percent": pct, "matched": matched, "missing": missing, "extra": extra}
