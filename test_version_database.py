from app.database.connection import SessionLocal

from app.database.company_repository import (
    create_company
)

from app.database.document_repository import (
    create_document
)

from app.database.version_repository import (
    create_version,
    list_versions,
    get_version,
    activate_version
)


with SessionLocal() as db:

    try:

        company = create_company(
            db, "Version Test Company"
        )

        company_id = company.company_id

        document = create_document(
            db, company_id
        )

        document_id = document.document_id

        version1 = create_version(
            db,
            company_id,
            document_id,
            "policy_v1.txt",
            ".txt"
        )

        assert version1.version == 1

        print("Test 1: Version 1 creation passed!")

        version1.status = "indexed"
        db.flush()

        activate_version(
            db, company_id, document_id, 1
        )

        assert document.active_version == 1

        print("Test 2: Version 1 activation passed!")

        version2 = create_version(
            db,
            company_id,
            document_id,
            "policy_v2.txt",
            ".txt"
        )

        assert version2.version == 2
        assert document.active_version == 1

        print("Test 3: Automatic versioning passed!")

        try:

            activate_version(
                db, company_id, document_id, 2
            )

        except ValueError:

            assert document.active_version == 1

            print(
                "Test 4: Unprocessed version rejected!"
            )

        else:

            raise AssertionError(
                "Invalid version activated"
            )

        version2.status = "indexed"
        db.flush()

        activate_version(
            db, company_id, document_id, 2
        )

        assert document.active_version == 2

        print("Test 5: Version 2 activation passed!")

        versions = list_versions(
            db, company_id, document_id
        )

        assert len(versions) == 2

        print("Test 6: Version history passed!")

        old_version = get_version(
            db, company_id, document_id, 1
        )

        assert old_version.original_name == "policy_v1.txt"

        print("Test 7: Old version retrieval passed!")

        print("\nAll version database tests passed!")

    finally:

        db.rollback()

        print("Test data rolled back.")
        