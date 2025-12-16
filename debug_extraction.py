# debug_extraction.py
import sys
import os

# ensure project src folder is importable
ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, "src")
if SRC not in sys.path:
    sys.path.insert(0, SRC)

# now import the extractor
from file_parser import read_text_from_file, _pdfminer_extract, _ocr_pdf

files = [
    os.path.join(ROOT, "Job_Description_Rajeev.pdf"),
    os.path.join(ROOT, "RAJEEV RESUME.pdf"),
]

for p in files:
    print("="*80)
    print("FILE:", p)
    if not os.path.exists(p):
        print(" -> Path not found:", p)
        continue

    try:
        txt = read_text_from_file(p)
        print("read_text_from_file() returned length:", len(txt))
        print("---- start preview ----")
        print((txt or "<EMPTY>")[:2000])
        print("---- end preview ----")
    except Exception as e:
        print("read_text_from_file() ERROR:", repr(e))

    try:
        pm = _pdfminer_extract(p)
        print("pdfminer length:", len(pm) if pm is not None else "<None>")
    except Exception as e:
        print("pdfminer ERROR:", repr(e))

    try:
        ocr = _ocr_pdf(p)
        print("ocr path length:", len(ocr) if ocr is not None else "<None>")
    except Exception as e:
        print("ocr ERROR:", repr(e))

print("done")
