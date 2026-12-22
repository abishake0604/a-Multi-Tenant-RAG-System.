
from app.rag.retriever import retrieve_documents


company_id = input("Enter company ID: ").strip()


while True:

    question = input("\nCustomer: ").strip()

    if question.lower() == "exit":
        break

    try:

        results = retrieve_documents(
            company_id,
            question
        )

        if not results:

            print("No documents found")

            continue

        print("\nRetrieved information:")

        for index, result in enumerate(
            results, start=1
        ):

            print(f"\nResult {index}")

            print("Chunk ID:", result["chunk_id"])

            print("Text:", result["text"])

            print("Metadata:", result["metadata"])

            print(
                "Distance:",
                round(result["distance"], 4)
            )

    except Exception as error:

        print("Error:", error)
