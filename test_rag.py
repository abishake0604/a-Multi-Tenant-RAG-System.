
from app.rag.pipeline import answer_question


company_id = input("Enter company ID: ").strip()


while True:

    question = input("\nCustomer: ").strip()

    if question.lower() == "exit":
        break

    if not question:
        continue

    try:

        result = answer_question(
            company_id,
            question
        )

        print("\nAI:", result["answer"])

        print("\nRetrieved Sources:")

        for source in result["sources"]:

            print("\nChunk ID:", source["chunk_id"])

            print("Text:", source["text"])

            print("Metadata:", source["metadata"])

            print(
                "Distance:",
                round(source["distance"], 4)
            )

    except Exception as error:

        print("Error:", error)
