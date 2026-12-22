from sqlalchemy import text
from app.database.connection import engine


try:

    with engine.connect() as connection:

        result = connection.execute(
            text("SELECT DATABASE(), CURRENT_USER()")
        )

        database_name, database_user = result.one()

        print("Database connection successful!")
        print("Database:", database_name)
        print("User:", database_user)

except Exception as error:

    print("Database connection failed:")
    print(error)