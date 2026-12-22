
from pathlib import Path

import fitz
import pandas as pd
from docx import Document


# Extract PDF documents
def extract_pdf(file_path):

    with fitz.open(file_path) as document:
        return "\n".join(
            page.get_text() for page in document
        )


# Extract Word documents
def extract_docx(file_path):

    document = Document(file_path)

    parts = [
        paragraph.text
        for paragraph in document.paragraphs
    ]

    for table in document.tables:
        for row in table.rows:
            parts.append(
                " | ".join(cell.text for cell in row.cells)
            )

    return "\n".join(parts)


# Extract TXT documents
def extract_txt(file_path):

    return Path(file_path).read_text(
        encoding="utf-8-sig"
    )


# Extract CSV documents
def extract_csv(file_path):

    data = pd.read_csv(file_path).fillna("")

    return dataframe_to_text(data)


# Extract Excel documents
def extract_excel(file_path):

    sheets = pd.read_excel(
        file_path,
        sheet_name=None
    )

    parts = []

    for sheet_name, data in sheets.items():

        parts.append(f"Sheet: {sheet_name}")

        parts.append(
            dataframe_to_text(data.fillna(""))
        )

    return "\n\n".join(parts)


# Convert tabular data into readable text
def dataframe_to_text(data):

    records = []

    for _, row in data.iterrows():

        record = " | ".join(
            f"{column}: {value}"
            for column, value in row.items()
        )

        records.append(record)

    return "\n".join(records)


# Main document loader
def load_document(file_path):

    file_path = Path(file_path)

    if not file_path.is_file():
        raise FileNotFoundError("Document not found")

    extension = file_path.suffix.lower()

    loaders = {
        ".pdf": extract_pdf,
        ".docx": extract_docx,
        ".txt": extract_txt,
        ".csv": extract_csv,
        ".xlsx": extract_excel
    }

    if extension not in loaders:
        raise ValueError("Unsupported file format")

    text = loaders[extension](file_path)

    text = text.strip()

    if not text:
        raise ValueError("No readable text found")

    return text
