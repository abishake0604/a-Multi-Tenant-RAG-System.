
from app.documents.manager import chunk_document

company_id = input("Enter company ID: ").strip()

document_id = input("Enter document ID: ").strip()

try:

    chunks = chunk_document(company_id, document_id)

    print("\nChunking completed successfully!")

    print("Total chunks:", len(chunks))

    for chunk in chunks:

        print("\nChunk ID:", chunk["chunk_id"])

        print("Text:", chunk["text"])

except Exception as error:

    print("Error:", error)
