
from app.rag.prompt import build_prompt


question = input("Enter customer question: ").strip()


retrieved_documents = [
    {
        "text": (
            "Customers can return products "
            "within 30 days of delivery."
        )
    }
]


try:

    messages = build_prompt(
        question,
        retrieved_documents
    )

    print("\nPrompt generated successfully!")

    for message in messages:

        print("\nRole:", message["role"])

        print("Content:")

        print(message["content"])

except Exception as error:

    print("Error:", error)
