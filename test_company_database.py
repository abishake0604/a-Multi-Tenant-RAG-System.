from app.database.connection import SessionLocal

from app.database.company_repository import (
    create_company,
    list_companies,
    get_company
)


with SessionLocal() as db:

    try:

        company = create_company(
            db,
            "MySQL Test Company"
        )

        company_id = company.company_id

        print("\nCompany creation successful!")
        print("Company ID:", company_id)
        print("Company Name:", company.company_name)

        companies = list_companies(db)

        assert any(
            item.company_id == company_id
            for item in companies
        )

        print("\nCompany listing successful!")
        print("Total companies:", len(companies))

        retrieved_company = get_company(
            db,
            company_id
        )

        assert retrieved_company.company_name == "MySQL Test Company"

        print("\nCompany retrieval successful!")
        print("Status:", retrieved_company.status)

        print("\nAll company database tests passed!")

    finally:

        db.rollback()

        print("Test data rolled back.")