"""
Robust file text extractor used by the resume analyser.
Supports: PDF (text + scanned via OCR), DOCX, TXT, images.
Requires: pdfminer.six, python-docx, docx2txt (fallback), pytesseract, pillow, pdf2image
System dependencies: Poppler (pdftoppm) and Tesseract-OCR in PATH or provided below.
"""

import os
import tempfile
from typing import Union

# ----- CONFIG: set these to your installed locations if needed -----
# If pdftoppm isn't on PATH, set POPPLER_PATH to the folder containing pdftoppm.exe
POPPLER_PATH = r"C:\Program Files\poppler\Library\bin"  # <-- update if your poppler is elsewhere
# If tesseract isn't on PATH, set TESSERACT_CMD to the full exe path
TESSERACT_CMD = r"C:\Program Files\Tesseract-OCR\tesseract.exe"  # <-- update if needed
# ------------------------------------------------------------------

# lazy imports
def _import_pdfminer():
    try:
        from pdfminer.high_level import extract_text_to_fp
        return extract_text_to_fp
    except Exception:
        return None

def _import_docx():
    try:
        import docx
        return docx
    except Exception:
        return None

def _import_docx2txt():
    try:
        import docx2txt
        return docx2txt
    except Exception:
        return None

def _import_pytesseract_and_pil():
    try:
        import pytesseract
        from PIL import Image
        return pytesseract, Image
    except Exception:
        return None, None

def _import_pdf2image():
    try:
        from pdf2image import convert_from_path
        return convert_from_path
    except Exception:
        return None

# helper: read DOCX
def _read_docx(path: str) -> str:
    docx_mod = _import_docx()
    if docx_mod:
        try:
            doc = docx_mod.Document(path)
            return "\n".join([p.text for p in doc.paragraphs])
        except Exception:
            pass
    # fallback to docx2txt
    docx2txt = _import_docx2txt()
    if docx2txt:
        try:
            return docx2txt.process(path) or ""
        except Exception:
            return ""
    return ""

# helper: extract text from pdf using pdfminer (for digital PDFs)
def _pdfminer_extract(path_or_bytes: Union[str, bytes]) -> str:
    extract_text_to_fp = _import_pdfminer()
    if not extract_text_to_fp:
        return ""
    try:
        import io
        output = io.StringIO()
        if isinstance(path_or_bytes, (bytes, bytearray)):
            # write bytes to temp file
            tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
            tmp.write(path_or_bytes)
            tmp.flush()
            tmp.close()
            fname = tmp.name
        else:
            fname = path_or_bytes
        with open(fname, "rb") as fh:
            extract_text_to_fp(fh, output)
        text = output.getvalue()
        # cleanup temp file if created
        if isinstance(path_or_bytes, (bytes, bytearray)):
            try:
                os.unlink(fname)
            except Exception:
                pass
        return text or ""
    except Exception:
        return ""

# helper: convert PDF pages to images and OCR with pytesseract
def _ocr_pdf(path: str) -> str:
    convert_from_path = _import_pdf2image()
    pytesseract, Image = _import_pytesseract_and_pil()

    if not convert_from_path or not pytesseract or not Image:
        return ""

    # set poppler path to convert_from_path if provided
    poppler_arg = {"poppler_path": POPPLER_PATH} if POPPLER_PATH and os.path.isdir(POPPLER_PATH) else {}
    # set tesseract cmd if provided
    if TESSERACT_CMD and os.path.isfile(TESSERACT_CMD):
        pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD

    try:
        pages = convert_from_path(path, dpi=300, **poppler_arg)
    except Exception:
        # if convert failed
        return ""

    text_chunks = []
    for i, page in enumerate(pages):
        try:
            # use PIL image directly
            txt = pytesseract.image_to_string(page)
            text_chunks.append(txt)
        except Exception:
            continue
    return "\n".join(text_chunks)

# helper: image files
def _read_image(path: str) -> str:
    pytesseract, Image = _import_pytesseract_and_pil()
    if not pytesseract or not Image:
        return ""
    if TESSERACT_CMD and os.path.isfile(TESSERACT_CMD):
        pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD
    try:
        img = Image.open(path)
        return pytesseract.image_to_string(img) or ""
    except Exception:
        return ""

# public API
def read_text_from_file(f: Union[str, bytes]) -> str:
    """
    Accepts:
      - file path (str)
      - raw bytes (bytes) for PDF
      - file-like objects with .read() and .name (e.g. Streamlit UploadedFile)
    Returns textual content (possibly from OCR).
    """
    # If it's a file-like object (UploadedFile), read bytes and delegate
    if hasattr(f, "read") and hasattr(f, "name"):
        try:
            data = f.read()
        except Exception:
            try:
                data = f.getvalue()
            except Exception:
                data = b""

        # If it's a text file, decode and return
        ext = os.path.splitext(getattr(f, "name", "") or "")[1].lower()
        if ext in {".txt", ".md"}:
            try:
                if isinstance(data, (bytes, bytearray)):
                    return data.decode("utf-8", errors="ignore")
                return str(data)
            except Exception:
                return ""

        # Otherwise write to temporary file and delegate to path-handling below
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=ext or ".bin")
        try:
            if isinstance(data, (bytes, bytearray)):
                tmp.write(data)
            else:
                tmp.write(str(data).encode("utf-8", errors="ignore"))
            tmp.flush()
            tmp.close()
            try:
                return read_text_from_file(tmp.name) or ""
            finally:
                try:
                    os.unlink(tmp.name)
                except Exception:
                    pass
        finally:
            pass

    # if bytes -> treat as pdf bytes (existing behavior)
    if isinstance(f, (bytes, bytearray)):
        txt = _pdfminer_extract(f)
        if txt and txt.strip():
            return txt
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
        tmp.write(f)
        tmp.flush()
        tmp.close()
        try:
            return _ocr_pdf(tmp.name) or ""
        finally:
            try:
                os.unlink(tmp.name)
            except Exception:
                pass

    # if str path:
    path = str(f)
    if not os.path.exists(path):
        return ""

    ext = os.path.splitext(path)[1].lower()
    if ext in {".txt", ".md"}:
        try:
            with open(path, "r", encoding="utf-8", errors="ignore") as fh:
                return fh.read()
        except Exception:
            return ""
    if ext in {".docx", ".doc"}:
        return _read_docx(path)
    if ext in {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp"}:
        return _read_image(path)
    if ext == ".pdf":
        # try digital text extraction first
        txt = _pdfminer_extract(path)
        if txt and txt.strip():
            return txt
        # fallback to OCR
        return _ocr_pdf(path) or ""
    # unknown extension
    return ""
