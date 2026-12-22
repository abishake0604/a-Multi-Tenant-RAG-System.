
from app.rag.retriever import retrieve_documents
from app.rag.prompt import build_prompt
from app.rag.query_processor import rewrite_query
from app.llm.gemini import (
    generate_response_with_retry,
    AIServiceUnavailableError,
    AIServiceConfigurationError
)


def answer_question(
    company_id,
    question,
    top_k=3,
    distance_threshold=0.95
):

    question = question.strip()

    if not question:
        raise ValueError("Question cannot be empty")

    retrieved_documents = retrieve_documents(
        company_id,
        question,
        top_k=top_k
    )

    relevant_documents = []

    for document in retrieved_documents:

        if document["distance"] <= distance_threshold:

            relevant_documents.append(document)

    search_question = question

    # Retry retrieval using a rewritten question
    if not relevant_documents:

        rewritten_question = rewrite_query(question)

        if rewritten_question != question:

            retrieved_documents = retrieve_documents(
                company_id,
                rewritten_question,
                top_k=top_k
            )

            for document in retrieved_documents:

                if document["distance"] <= distance_threshold:

                    relevant_documents.append(document)

            if relevant_documents:

                search_question = rewritten_question

    if not relevant_documents:

        return {
            "company_id": company_id,
            "question": question,
            "answer": (
                "I'm sorry, I don't have enough "
                "information to answer your question."
            ),
            "sources": []
        }

    messages = build_prompt(
        search_question,
        relevant_documents
    )


    try:

            answer = generate_response_with_retry(messages)

    except AIServiceUnavailableError:

        return {
                "company_id": company_id,
                "question": question,
                "answer": (
                    "I'm sorry, our service is temporarily "
                    "unavailable. Please try again shortly."
                ),
                "sources": [],
                "status": "service_unavailable"
            }

    except AIServiceConfigurationError:

        return {
                "company_id": company_id,
                "question": question,
                "answer": (
                    "I'm sorry, our AI service is currently "
                    "unavailable. Please contact support."
                ),
                "sources": [],
                "status": "service_configuration_error"
            }

    return {
            "company_id": company_id,
            "question": question,
            "answer": answer,
            "sources": relevant_documents
        }