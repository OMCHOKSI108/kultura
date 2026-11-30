"""
Kultura Document Parser (First-Party)
Converts PDF, DOCX, XLSX, HTML, CSV, JSON, and Markdown files into clean Markdown.
"""

import io
from bs4 import BeautifulSoup
from docx import Document
from fastapi import FastAPI, File, HTTPException, UploadFile
from openpyxl import load_workbook
from pypdf import PdfReader

app = FastAPI(title="Kultura Document Parser", version="0.2.0")


def _extract_markdown(filename: str, raw: bytes) -> str:
    lower = filename.lower()

    if lower.endswith(".pdf"):
        reader = PdfReader(io.BytesIO(raw))
        pages = []
        for idx, page in enumerate(reader.pages, start=1):
            txt = (page.extract_text() or "").strip()
            if txt:
                pages.append(f"## Page {idx}\n\n{txt}")
        return "\n\n".join(pages)

    if lower.endswith(".docx"):
        doc = Document(io.BytesIO(raw))
        lines = [p.text.strip() for p in doc.paragraphs if p.text and p.text.strip()]
        return "\n\n".join(lines)

    if lower.endswith(".xlsx"):
        wb = load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
        out = []
        for sheet in wb.sheetnames:
            ws = wb[sheet]
            out.append(f"## Sheet: {sheet}")
            for row in ws.iter_rows(values_only=True):
                cells = [str(c) if c is not None else "" for c in row]
                if any(cells):
                    out.append(" | ".join(cells))
        return "\n".join(out)

    if lower.endswith((".html", ".htm")):
        soup = BeautifulSoup(raw.decode("utf-8", errors="replace"), "html.parser")
        for tag in soup(["script", "style", "noscript"]):
            tag.decompose()
        return "\n".join(line.strip() for line in soup.get_text("\n").splitlines() if line.strip())

    return raw.decode("utf-8", errors="replace")


@app.get("/health")
def health():
    return {"status": "ok", "service": "kultura-docling"}


@app.post("/v1alpha/convert/file")
async def convert_file(files: UploadFile = File(...)):
    raw = await files.read()
    if not raw:
        raise HTTPException(status_code=400, detail="Empty file uploaded")
    try:
        md = _extract_markdown(files.filename or "document.txt", raw)
        return {"document": {"filename": files.filename, "md_content": md}}
    except Exception as e:
        raise HTTPException(status_code=422, detail=f"Failed to parse document: {e}")
