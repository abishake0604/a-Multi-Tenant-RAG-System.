
from app.documents.manager import upload_document

company_id = input("Enter company ID: ").strip()
file_path = input("Enter document path: ").strip()

try:
    document = upload_document(company_id, file_path)

    print("Document uploaded successfully!")
    print("Document ID:", document["document_id"])
    print("Company ID:", document["company_id"])
    print("Status:", document["status"])

except Exception as error:
    print("Error:", error)
