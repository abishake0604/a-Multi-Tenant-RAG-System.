from getpass import getpass
from sqlalchemy.exc import SQLAlchemyError

from app.database.connection import SessionLocal
from app.database.user_repository import create_user


def main():

    full_name = input("Enter full name: ").strip()

    email = input("Enter email: ").strip()

    password = getpass("Enter password: ")

    confirm_password = getpass("Confirm password: ")

    if password != confirm_password:
        print("Passwords do not match")
        return

    with SessionLocal() as db:

        try:

            user = create_user(
                db=db,
                full_name=full_name,
                email=email,
                password=password,
                role="super_admin",
                company_id=None
            )

            user_id = user.user_id

            db.commit()

            print("\nSuper Admin created successfully!")
            print("User ID:", user_id)
            print("Email:", email.lower())
            print("Role: super_admin")

        except ValueError as error:

            db.rollback()
            print("Error:", error)

        except SQLAlchemyError:

            db.rollback()
            print("Database error. Account creation failed.")


if __name__ == "__main__":
    main()