"""Turn uploaded files into text, and text into chunks."""
from pathlib import Path

import fitz
import pandas as pd
from docx import Document


def extract_pdf(file_path):
    with fitz.open(file_path) as document:
        return "\n".join(page.get_text() for page in document)


def extract_docx(file_path):
    document = Document(file_path)
    parts = [paragraph.text for paragraph in document.paragraphs]
    parts += [
        " | ".join(cell.text for cell in row.cells)
        for table in document.tables
        for row in table.rows
    ]
    return "\n".join(parts)


def extract_txt(file_path):
    return file_path.read_text(encoding="utf-8-sig")


def extract_csv(file_path):
    return dataframe_to_text(pd.read_csv(file_path))


def extract_excel(file_path):
    parts = []
    for sheet_name, data in pd.read_excel(file_path, sheet_name=None).items():
        parts += [f"Sheet: {sheet_name}", dataframe_to_text(data)]
    return "\n\n".join(parts)


def dataframe_to_text(data):
    return "\n".join(
        " | ".join(f"{column}: {value}" for column, value in row.items())
        for _, row in data.fillna("").iterrows()
    )


LOADERS = {
    ".pdf": extract_pdf,
    ".docx": extract_docx,
    ".txt": extract_txt,
    ".csv": extract_csv,
    ".xlsx": extract_excel,
}


def load_document(file_path):
    file_path = Path(file_path)

    if not file_path.is_file():
        raise FileNotFoundError("Document not found")

    loader = LOADERS.get(file_path.suffix.lower())
    if loader is None:
        raise ValueError("Unsupported file format")

    text = loader(file_path).strip()
    if not text:
        raise ValueError("No readable text found")
    return text


def chunk_text(text, chunk_size=150, overlap=30):
    """Split text into overlapping chunks, measured in words."""
    if chunk_size <= 0:
        raise ValueError("Invalid chunk size")
    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("Invalid overlap")

    words = text.split()
    chunks = []

    for start in range(0, len(words), chunk_size - overlap):
        end = start + chunk_size
        chunks.append(" ".join(words[start:end]))
        if end >= len(words):
            break

    return chunks
