"""FastAPI application and company, document and chat endpoints."""
import shutil
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi import APIRouter, Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app import repository
from app.auth import require_super_admin
from app.auth import router as auth_router
from app.channels import router as channels_router
from app.companies import get_company, register_company
from app.database import get_db
from app.documents import (
    ALLOWED_EXTENSIONS,
    get_document,
    list_documents,
    retry_failed_document,
    retry_failed_version,
    update_document,
    upload_and_process_document,
)
from app.rag import answer_question

app = FastAPI(title="AI Customer Support API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)

# Every company endpoint requires a super admin.
companies = APIRouter(prefix="/companies", dependencies=[Depends(require_super_admin)])


class CompanyCreate(BaseModel):
    company_name: str = Field(min_length=1, max_length=100)


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)


@contextmanager
def http_errors():
    """Report invalid input as 400 and missing records as 404."""
    try:
        yield
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    except FileNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error))


@contextmanager
def saved_upload(file):
    """Save an upload to a temporary file and yield its path."""
    filename = Path(file.filename or "").name
    if not filename or filename in {".", ".."}:
        raise ValueError("Invalid filename")
    if Path(filename).suffix.lower() not in ALLOWED_EXTENSIONS:
        raise ValueError("Unsupported file type")

    with TemporaryDirectory() as folder:
        path = Path(folder) / filename
        with open(path, "wb") as destination:
            shutil.copyfileobj(file.file, destination)
        yield str(path)


def company_response(company):
    return {
        "company_id": company.company_id,
        "company_name": company.company_name,
        "status": company.status,
        "created_at": company.created_at,
    }


@app.get("/")
def root():
    return {"message": "AI Customer Support API is running"}


@app.get("/health")
def health_check():
    return {"status": "healthy"}


@companies.post("", status_code=201)
def create_company(request: CompanyCreate):
    with http_errors():
        return register_company(request.company_name)


@companies.get("")
def get_companies(db: Session = Depends(get_db)):
    found = repository.list_companies(db)
    return {
        "total_companies": len(found),
        "companies": [company_response(company) for company in found],
    }


@companies.get("/{company_id}")
def get_company_details(company_id: str, db: Session = Depends(get_db)):
    with http_errors():
        return company_response(repository.get_company(db, company_id))


@companies.post("/{company_id}/documents", status_code=201)
def upload_company_document(company_id: str, file: UploadFile = File(...)):
    with http_errors():
        get_company(company_id)
        with saved_upload(file) as path:
            return upload_and_process_document(company_id, path)


@companies.get("/{company_id}/documents")
def get_company_documents(company_id: str):
    with http_errors():
        documents = list_documents(company_id)
        return {
            "company_id": company_id,
            "total_documents": len(documents),
            "documents": documents,
        }


@companies.get("/{company_id}/documents/{document_id}")
def get_document_details(company_id: str, document_id: str):
    with http_errors():
        return get_document(company_id, document_id)


@companies.put("/{company_id}/documents/{document_id}")
def update_company_document(
    company_id: str, document_id: str, file: UploadFile = File(...)
):
    with http_errors():
        get_document(company_id, document_id)
        with saved_upload(file) as path:
            return update_document(company_id, document_id, path)


@companies.post("/{company_id}/documents/{document_id}/retry")
def retry_company_document(company_id: str, document_id: str):
    with http_errors():
        get_document(company_id, document_id)
        return retry_failed_document(company_id, document_id)


@companies.post("/{company_id}/documents/{document_id}/versions/{version}/retry")
def retry_company_document_version(company_id: str, document_id: str, version: int):
    with http_errors():
        get_document(company_id, document_id)
        return retry_failed_version(company_id, document_id, version)


@companies.post("/{company_id}/chat")
def chat_with_company(company_id: str, request: ChatRequest):
    with http_errors():
        get_company(company_id)
        result = answer_question(company_id, request.question)

    if result.get("status") in {"service_unavailable", "service_configuration_error"}:
        raise HTTPException(status_code=503, detail=result["answer"])
    return result


app.include_router(auth_router)
app.include_router(companies)
app.include_router(channels_router)
