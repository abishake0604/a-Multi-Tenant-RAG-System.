from fastapi import FastAPI, HTTPException, Depends
from sqlalchemy.orm import Session
from app.auth.dependencies import require_super_admin
from app.database.connection import get_db
from fastapi.middleware.cors import CORSMiddleware
from app.auth.routes import router as auth_router

from app.database.company_repository import (
    list_companies as db_list_companies,
    get_company as db_get_company
)

from pydantic import BaseModel, Field
from app.companies.manager import (
    register_company,
    get_company
)

import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi import UploadFile, File

from app.documents.manager import (
    upload_and_process_document,
    ALLOWED_EXTENSIONS,
    list_documents,
    get_document,
    update_document,
    retry_failed_document,
    retry_failed_version
)

from app.rag.pipeline import answer_question


app = FastAPI(
    title="AI Customer Support API",
    version="1.0.0"
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Authorization", "Content-Type"]
)


app.include_router(auth_router)


@app.get("/")
def root():

    return {
        "message": "AI Customer Support API is running"
    }


@app.get("/health")
def health_check():

    return {
        "status": "healthy"
    }


class CompanyCreate(BaseModel):

    company_name: str = Field(
        min_length=1,
        max_length=100
    )


@app.post(
    "/companies",
    status_code=201,
    dependencies=[Depends(require_super_admin)]
)
def create_company(request: CompanyCreate):

    try:

        result = register_company(request.company_name)

        return result

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


@app.get(
    "/companies",
    dependencies=[Depends(require_super_admin)]
)
def get_companies(db: Session = Depends(get_db)):

    companies = db_list_companies(db)

    return {
        "total_companies": len(companies),
        "companies": [
            {
                "company_id": company.company_id,
                "company_name": company.company_name,
                "status": company.status,
                "created_at": company.created_at
            }
            for company in companies
        ]
    }


@app.get(
    "/companies/{company_id}",
    dependencies=[Depends(require_super_admin)]
)
def get_company_details(
    company_id: str,
    db: Session = Depends(get_db)
):

    try:

        company = db_get_company(db, company_id)

        return {
            "company_id": company.company_id,
            "company_name": company.company_name,
            "status": company.status,
            "created_at": company.created_at
        }

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except FileNotFoundError as error:

        raise HTTPException(
            status_code=404,
            detail=str(error)
        )


@app.post(
    "/companies/{company_id}/documents",
    status_code=201,
    dependencies=[Depends(require_super_admin)]
)
def upload_company_document(
    company_id: str,
    file: UploadFile = File(...)
):

    try:
        get_company(company_id)

        filename = Path(file.filename or "").name

        if not filename or filename in {".", ".."}:
            raise ValueError("Invalid filename")

        extension = Path(filename).suffix.lower()

        if extension not in ALLOWED_EXTENSIONS:
            raise ValueError("Unsupported file type")

        with TemporaryDirectory() as temporary_folder:

            temporary_path = Path(temporary_folder) / filename

            with open(temporary_path, "wb") as destination:
                shutil.copyfileobj(file.file, destination)

            result = upload_and_process_document(
                company_id,
                str(temporary_path)
            )

        return result

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except FileNotFoundError as error:

        raise HTTPException(
            status_code=404,
            detail=str(error)
        )

    finally:
        file.file.close()


@app.get(
    "/companies/{company_id}/documents",
    dependencies=[Depends(require_super_admin)]
)
def get_company_documents(company_id: str):

    try:
        documents = list_documents(company_id)

        return {
            "company_id": company_id,
            "total_documents": len(documents),
            "documents": documents
        }

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except FileNotFoundError as error:

        raise HTTPException(
            status_code=404,
            detail=str(error)
        )


@app.get(
    "/companies/{company_id}/documents/{document_id}",
    dependencies=[Depends(require_super_admin)]
)
def get_document_details(
    company_id: str,
    document_id: str
):

    try:
        return get_document(company_id, document_id)

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except FileNotFoundError as error:

        raise HTTPException(
            status_code=404,
            detail=str(error)
        )


@app.put(
    "/companies/{company_id}/documents/{document_id}",
    dependencies=[Depends(require_super_admin)]
)
def update_company_document(
    company_id: str,
    document_id: str,
    file: UploadFile = File(...)
):

    try:
        get_document(company_id, document_id)

        filename = Path(file.filename or "").name

        if not filename or filename in {".", ".."}:
            raise ValueError("Invalid filename")

        extension = Path(filename).suffix.lower()

        if extension not in ALLOWED_EXTENSIONS:
            raise ValueError("Unsupported file type")

        with TemporaryDirectory() as temporary_folder:

            temporary_path = Path(temporary_folder) / filename

            with open(temporary_path, "wb") as destination:
                shutil.copyfileobj(file.file, destination)

            result = update_document(
                company_id,
                document_id,
                str(temporary_path)
            )

        return result

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except FileNotFoundError as error:

        raise HTTPException(
            status_code=404,
            detail=str(error)
        )

    finally:
        file.file.close()


@app.post(
    "/companies/{company_id}/documents/{document_id}/retry",
    dependencies=[Depends(require_super_admin)]
)
def retry_company_document(
    company_id: str,
    document_id: str
):

    try:
        get_document(company_id, document_id)

        result = retry_failed_document(
            company_id,
            document_id
        )

        return result

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except FileNotFoundError as error:

        raise HTTPException(
            status_code=404,
            detail=str(error)
        )


@app.post(
    "/companies/{company_id}/documents/{document_id}/versions/{version}/retry",
    dependencies=[Depends(require_super_admin)]
)
def retry_company_document_version(
    company_id: str,
    document_id: str,
    version: int
):

    try:
        get_document(company_id, document_id)

        result = retry_failed_version(
            company_id,
            document_id,
            version
        )

        return result

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except FileNotFoundError as error:

        raise HTTPException(
            status_code=404,
            detail=str(error)
        )


class ChatRequest(BaseModel):

    question: str = Field(
        min_length=1,
        max_length=2000
    )


@app.post(
    "/companies/{company_id}/chat",
    dependencies=[Depends(require_super_admin)]
)
def chat_with_company(
    company_id: str,
    request: ChatRequest
):

    try:
        get_company(company_id)

        result = answer_question(
            company_id,
            request.question
        )

        if result.get("status") in {
            "service_unavailable",
            "service_configuration_error"
        }:
            raise HTTPException(
                status_code=503,
                detail=result["answer"]
            )

        return result

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except FileNotFoundError as error:

        raise HTTPException(
            status_code=404,
            detail=str(error)
        )