from app.documents.manager import upload_and_process_document

company_id = input("Enter company ID: ").strip()

file_path = input("Enter document path: ").strip()

try:

    result = upload_and_process_document(
        company_id, file_path
    )

    print("\nDocument processed successfully!\n")

    for key, value in result.items():
        print(f"{key}: {value}")

except Exception as error:

    print("Error:", error)