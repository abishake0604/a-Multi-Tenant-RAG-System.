
from app.documents.manager import index_document


company_id = input("Enter company ID: ").strip()

document_id = input("Enter document ID: ").strip()


try:

    result = index_document(
        company_id,
        document_id
    )

    print("\nDocument indexing successful!")

    for key, value in result.items():

        print(f"{key}: {value}")

except Exception as error:

    print("Error:", error)
