
from app.documents.manager import create_document_version


company_id = input("Enter company ID: ").strip()

document_id = input("Enter document ID: ").strip()

file_path = input("Enter updated file path: ").strip()


try:

    result = create_document_version(
        company_id,
        document_id,
        file_path
    )

    print("\nNew document version created!")

    for key, value in result.items():

        print(f"{key}: {value}")

except Exception as error:

    print("Error:", error)
