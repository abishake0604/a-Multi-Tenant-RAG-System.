from app.database.connection import SessionLocal

from app.database.company_repository import (
    create_company
)

from app.database.document_repository import (
    create_document,
    list_documents,
    get_document
)


with SessionLocal() as db:

    try:

        company_a = create_company(
            db, "Test Company A"
        )

        company_b = create_company(
            db, "Test Company B"
        )

        document = create_document(
            db, company_a.company_id
        )

        document_id = document.document_id

        assert document.active_version is None
        assert document.status == "pending_processing"

        print("\nTest 1: Document creation passed!")
        print("Document ID:", document_id)

        documents = list_documents(
            db, company_a.company_id
        )

        assert len(documents) == 1
        assert documents[0].document_id == document_id

        print("\nTest 2: Document listing passed!")

        retrieved_document = get_document(
            db,
            company_a.company_id,
            document_id
        )

        assert retrieved_document.document_id == document_id

        print("\nTest 3: Document retrieval passed!")

        company_b_documents = list_documents(
            db, company_b.company_id
        )

        assert len(company_b_documents) == 0

        print("\nTest 4: Company document isolation passed!")

        try:

            get_document(
                db,
                company_b.company_id,
                document_id
            )

        except FileNotFoundError:

            print("\nTest 5: Cross-company access rejected!")

        else:

            raise AssertionError(
                "Company isolation failed"
            )

        print("\nAll document database tests passed!")

    finally:

        db.rollback()

        print("Test data rolled back.")