
from app.documents.manager import process_document

company_id = input("Enter company ID: ").strip()

document_id = input("Enter document ID: ").strip()

try:

    result = process_document(
        company_id,
        document_id
    )

    print("\nDocument extracted successfully!")

    print("Company ID:", result["company_id"])
    print("Document ID:", result["document_id"])
    print("Version:", result["version"])
    print("Status:", result["status"])
    print("Characters:", result["character_count"])
    print("Saved at:", result["processed_path"])

except Exception as error:

    print("Error:", error)
