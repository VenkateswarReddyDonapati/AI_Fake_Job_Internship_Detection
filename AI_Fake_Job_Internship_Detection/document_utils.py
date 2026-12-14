from pathlib import Path

def extract_text(path, ext):
    ext = ext.lower()
    if ext == "txt":
        return Path(path).read_text(encoding="utf-8", errors="ignore")
    if ext == "pdf":
        from pypdf import PdfReader
        return "\n".join(page.extract_text() or "" for page in PdfReader(path).pages)
    if ext == "docx":
        from docx import Document
        doc = Document(path)
        return "\n".join(p.text for p in doc.paragraphs)
    if ext in {"png", "jpg", "jpeg"}:
        try:
            import pytesseract
            from PIL import Image
            return pytesseract.image_to_string(Image.open(path))
        except Exception as exc:
            raise RuntimeError("Image OCR needs Tesseract installed and pytesseract configured.") from exc
    raise ValueError("Unsupported format")
