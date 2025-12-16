# pdftoppm_fallback.py
import subprocess, os, tempfile, sys
from PIL import Image
import pytesseract

POPPLER_BIN = r"C:\Program Files\poppler\Library\bin\pdftoppm.exe"
PDF = r"C:\project\resume_analyser\RAJEEV RESUME.pdf"

print("Checking paths...")
print("POPPLER_BIN exists:", os.path.isfile(POPPLER_BIN))
print("PDF exists:", os.path.isfile(PDF))

tmpdir = tempfile.mkdtemp(prefix="pdftoppm_fallback_")
out_pref = os.path.join(tmpdir, "page")
cmd = f'"{POPPLER_BIN}" -f 1 -l 1 -png "{PDF}" "{out_pref}"'
print("Running cmd:", cmd)
proc = subprocess.run(cmd, shell=True, capture_output=True, text=True)
print("returncode:", proc.returncode)
print("stdout:")
print(proc.stdout)
print("stderr:")
print(proc.stderr)

imgs = [os.path.join(tmpdir, f) for f in os.listdir(tmpdir) if f.endswith(".png")]
print("Generated images:", imgs)

if imgs:
    print("Opening first image...")
    img = Image.open(imgs[0])
    img.save(os.path.join(tmpdir, "debug_saved_page0.png"))
    print("Saved debug image to:", os.path.join(tmpdir, "debug_saved_page0.png"))
    txt = pytesseract.image_to_string(img)
    print("OCR length:", len(txt))
    print("OCR sample:", txt[:300].replace("\n"," "))
else:
    print("No images generated.")
