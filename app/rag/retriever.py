from app.database.connection import SessionLocal

from app.database.document_repository import (
    list_documents as db_list_documents
)

from app.database.version_repository import (
    get_version as db_get_version
)

from app.rag.embeddings import generate_embeddings
from app.rag.vector_store import get_company_collection




def get_active_version_filter(company_id):

    active_documents = []

    with SessionLocal() as db:

        documents = db_list_documents(
            db, company_id
        )

        for document in documents:

            if document.active_version is None:
                continue

            if document.status != "indexed":
                continue

            version = db_get_version(
                db,
                company_id,
                document.document_id,
                document.active_version
            )

            if version.status != "indexed":
                continue

            active_documents.append({
                "$and": [
                    {
                        "document_id": {
                            "$eq": document.document_id
                        }
                    },
                    {
                        "version": {
                            "$eq": document.active_version
                        }
                    }
                ]
            })

    if not active_documents:
        return None

    if len(active_documents) == 1:
        return active_documents[0]

    return {"$or": active_documents}

def retrieve_documents(company_id, question, top_k=3):

    question = question.strip()

    if not question:
        raise ValueError("Question cannot be empty")

    if top_k <= 0:
        raise ValueError("Invalid top_k value")

    collection = get_company_collection(company_id)

    total_vectors = collection.count()

    if total_vectors == 0:
        return []

    active_filter = get_active_version_filter(
        company_id
    )

    if active_filter is None:
        return []

    question_embedding = generate_embeddings(
        [question]
    )[0]

    results = collection.query(
        query_embeddings=[question_embedding],

        n_results=min(top_k, total_vectors),

        where=active_filter,

        include=[
            "documents",
            "metadatas",
            "distances"
        ]
    )

    retrieved_documents = []

    for index, document in enumerate(
        results["documents"][0]
    ):

        retrieved_documents.append({

            "chunk_id": results["ids"][0][index],

            "text": document,

            "metadata": results["metadatas"][0][index],

            "distance": results["distances"][0][index]

        })

    return retrieved_documents
