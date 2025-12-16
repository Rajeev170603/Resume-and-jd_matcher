import fitz   # PyMuPDF

PDF_PATH = "RAJEEV RESUME.pdf"

try:
    doc = fitz.open(PDF_PATH)
    print("Pages:", doc.page_count)

    text = ""
    for i in range(doc.page_count):
        page = doc.load_page(i)
        text += page.get_text()

    print("\n--- RAW TEXT (first 1000 chars) ---\n")
    print(text[:1000] or "NO TEXT FOUND")
except Exception as e:
    print("ERROR:", e)
