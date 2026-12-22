
import re
import chromadb

from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[2]

VECTOR_DB_PATH = BASE_DIR / "vector_db"

VECTOR_DB_PATH.mkdir(
    parents=True,
    exist_ok=True
)


client = chromadb.PersistentClient(
    path=str(VECTOR_DB_PATH)
)


def get_company_collection(company_id):

    if not re.fullmatch(
        r"company_[a-f0-9]{32}", company_id
    ):
        raise ValueError("Invalid company ID")

    company_path = BASE_DIR / "storage" / company_id

    if not (company_path / "metadata.json").is_file():
        raise ValueError("Company does not exist")

    collection = client.get_or_create_collection(
        name=company_id,
        metadata={"hnsw:space": "cosine"}
    )

    return collection


def store_embeddings(company_id, chunks, embeddings):

    if not chunks:
        raise ValueError("No chunks provided")

    if len(chunks) != len(embeddings):
        raise ValueError("Embedding count mismatch")

    if any(
        chunk["company_id"] != company_id
        for chunk in chunks
    ):
        raise ValueError("Company mismatch")

    collection = get_company_collection(company_id)

    collection.upsert(
        ids=[
            chunk["chunk_id"]
            for chunk in chunks
        ],

        documents=[
            chunk["text"]
            for chunk in chunks
        ],

        embeddings=embeddings,

        metadatas=[
            {
                "company_id": chunk["company_id"],
                "document_id": chunk["document_id"],
                "version": chunk["version"]
            }
            for chunk in chunks
        ]
    )

    return collection.count()




def delete_document_version(
    company_id, document_id, version
):

    collection = get_company_collection(company_id)

    collection.delete(
        where={
            "$and": [
                {
                    "document_id": {
                        "$eq": document_id
                    }
                },
                {
                    "version": {
                        "$eq": version
                    }
                }
            ]
        }
    )

    return collection.count()
