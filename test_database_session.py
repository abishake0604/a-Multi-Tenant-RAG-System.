from sqlalchemy import text
from app.database.connection import get_db


session_generator = get_db()

db = next(session_generator)

try:

    result = db.execute(
        text("SELECT 1")
    ).scalar_one()

    assert result == 1

    print("Database session created successfully!")
    print("Query result:", result)

finally:

    session_generator.close()

    print("Database session cleanup completed!")