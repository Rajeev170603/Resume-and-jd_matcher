# ocr_quick_test.py
from pdf2image import convert_from_path
import pytesseract
import os
from PIL import Image, ImageOps, ImageFilter

POPPLER_PATH = r"C:\Program Files\poppler\Library\bin"   # <-- confirm this
TESSERACT_CMD = r"C:\Program Files\Tesseract-OCR\tesseract.exe"  # <-- confirm this
TEST_PDF = r"C:\project\resume_analyser\RAJEEV RESUME.pdf"  # <-- set to one of your PDF files

print("POPPLER_PATH exists:", os.path.isdir(POPPLER_PATH))
print("TESSERACT_CMD exists:", os.path.isfile(TESSERACT_CMD))

pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD
try:
    print("Tesseract version:", pytesseract.get_tesseract_version())
except Exception as e:
    print("Tesseract error:", e)

try:
    pages = convert_from_path(TEST_PDF, dpi=300, poppler_path=POPPLER_PATH)
    print("Converted pages:", len(pages))
    out = "ocr_debug_page0.png"
    pages[0].save(out)
    print("Saved page image to:", out)
    # simple OCR
    txt_raw = pytesseract.image_to_string(pages[0])
    print("OCR raw length:", len(txt_raw))
    print("OCR raw sample:", txt_raw[:400].replace("\n"," "))

    # preprocessing attempt
    img = pages[0].convert("L")
    img = ImageOps.autocontrast(img)
    img = img.filter(ImageFilter.MedianFilter())
    img.save("ocr_debug_page0_pre.png")
    txt_pre = pytesseract.image_to_string(img)
    print("OCR preprocessed length:", len(txt_pre))
    print("OCR preprocessed sample:", txt_pre[:400].replace("\n"," "))
    print("Saved preprocessed image to: ocr_debug_page0_pre.png")
except Exception as e:
    print("pdf2image/pytesseract error:", e)
