
from app.documents.manager import update_document


company_id = input("Enter company ID: ").strip()

document_id = input("Enter document ID: ").strip()

file_path = input("Enter updated file path: ").strip()


try:

    result = update_document(
        company_id,
        document_id,
        file_path
    )

    print("\nDocument updated successfully!")

    for key, value in result.items():

        print(f"{key}: {value}")

except Exception as error:

    print("Error:", error)
