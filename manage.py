"""Admin and debugging commands. Run `uv run python manage.py --help`."""
import argparse
import json
from getpass import getpass

# App modules are imported inside each command, so that one command does not
# need the configuration (or slow model imports) of another.


def show(result):
    print(json.dumps(result, indent=2, ensure_ascii=False, default=str))


def create_admin(args):
    """Create a Super Admin account."""
    from app.database import SessionLocal
    from app.repository import create_user

    full_name = input("Enter full name: ")
    email = input("Enter email: ")
    password = getpass("Enter password: ")
    if password != getpass("Confirm password: "):
        raise ValueError("Passwords do not match")

    with SessionLocal.begin() as db:
        user = create_user(db, full_name, email, password, role="super_admin")
        user_id = user.user_id
    print("Super Admin created:", user_id)


def check(args):
    """Check the MySQL connection and list the available Gemini models."""
    from sqlalchemy import text

    from app.database import engine

    with engine.connect() as connection:
        database, user = connection.execute(
            text("SELECT DATABASE(), CURRENT_USER()")
        ).one()
    print(f"Database: connected to {database} as {user}")

    from app.llm import client, model_name

    print("Configured Gemini model:", model_name)
    for model in client.models.list():
        if "generateContent" in (model.supported_actions or []):
            print(" ", model.name)


def create_company(args):
    """Register a company."""
    from app.companies import register_company

    show(register_company(args.name))


def upload(args):
    """Upload and index a new document."""
    from app.documents import upload_and_process_document

    show(upload_and_process_document(args.company_id, args.file))


def update(args):
    """Replace a document with a new version."""
    from app.documents import update_document

    show(update_document(args.company_id, args.document_id, args.file))


def retry(args):
    """Retry a failed document, or one failed version of it."""
    from app.documents import retry_failed_document, retry_failed_version

    if args.version is None:
        show(retry_failed_document(args.company_id, args.document_id))
    else:
        show(retry_failed_version(args.company_id, args.document_id, args.version))


def search(args):
    """Show the document chunks that match a question."""
    from app.rag import retrieve_documents

    show(retrieve_documents(args.company_id, args.question))


def ask(args):
    """Answer a question the way the chatbot would."""
    from app.rag import answer_question

    show(answer_question(args.company_id, args.question))


def connect_whatsapp(args):
    """Connect a WhatsApp number to a company."""
    from app.channels import connect_whatsapp

    token = getpass("WhatsApp access token: ").strip()
    show(connect_whatsapp(
        args.company_id, args.phone_number_id, args.business_account_id, token
    ))


def connect_instagram(args):
    """Connect an Instagram professional account to a company."""
    from app.channels import connect_instagram

    token = getpass("Instagram access token: ").strip()
    show(connect_instagram(args.company_id, token))


COMMANDS = {
    "create-admin": (create_admin, []),
    "check": (check, []),
    "create-company": (create_company, ["name"]),
    "upload": (upload, ["company_id", "file"]),
    "update": (update, ["company_id", "document_id", "file"]),
    "retry": (retry, ["company_id", "document_id"]),
    "search": (search, ["company_id", "question"]),
    "ask": (ask, ["company_id", "question"]),
    "connect-whatsapp": (
        connect_whatsapp, ["company_id", "phone_number_id", "business_account_id"]
    ),
    "connect-instagram": (connect_instagram, ["company_id"]),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)

    for name, (function, arguments) in COMMANDS.items():
        command = commands.add_parser(name, help=function.__doc__)
        for argument in arguments:
            command.add_argument(argument)
        if name == "retry":
            command.add_argument("--version", type=int)

    args = parser.parse_args()
    try:
        COMMANDS[args.command][0](args)
    except (ValueError, FileNotFoundError) as error:
        parser.exit(1, f"Error: {error}\n")


if __name__ == "__main__":
    main()
