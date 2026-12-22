
from app.documents.manager import process_document_version


company_id = input("Enter company ID: ").strip()

document_id = input("Enter document ID: ").strip()


try:

    version = int(input("Enter version number: "))

    result = process_document_version(
        company_id,
        document_id,
        version
    )

    print("\nDocument version processed successfully!")

    for key, value in result.items():

        print(f"{key}: {value}")

except Exception as error:

    print("Error:", error)
