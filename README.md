# Multi-Tenant RAG System

An AI-powered, multi-tenant customer support platform that enables multiple companies to provide intelligent, company-specific customer support using Retrieval-Augmented Generation (RAG) and Large Language Models (LLMs).

## Features

- Multi-tenant architecture
- Company-specific knowledge bases
- LLM-powered customer support
- Semantic document retrieval
- Automatic query rewriting and spelling correction
- Document uploading and processing
- Automatic document versioning
- Failed document processing recovery
- JWT-based authentication
- Super Admin Dashboard
- WhatsApp integration (under development)

## Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python, TypeScript |
| Frontend | React, Vite, Tailwind CSS |
| Backend | FastAPI |
| Database | MySQL |
| Vector database | ChromaDB |
| Embedding model | all-MiniLM-L6-v2 |
| LLM | Google Gemini |
| Authentication | JWT, Argon2 |
| Database migrations | Alembic |

## System Architecture

Customer Question → Query Processing → Embedding Generation → Company-Specific Document Retrieval → Prompt Generation → LLM → AI Response

## Project Structure

- `app/auth/` — Authentication and authorization
- `app/companies/` — Company management
- `app/database/` — Database models and repositories
- `app/documents/` — Document processing and versioning
- `app/rag/` — Retrieval-Augmented Generation
- `app/llm/` — LLM integration
- `frontend/` — Super Admin Dashboard
- `migrations/` — Database migrations
- `requirements.txt` — Python dependencies
- `.env.example` — Environment configuration template

## Installation and Setup

### Prerequisites

- Python 3.12
- Node.js 22+
- MySQL
- Git
- Gemini API key

### Backend Setup

Create and activate a Python virtual environment:

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Create the environment configuration:

```bash
cp .env.example .env
```

Configure the Gemini API key, MySQL credentials and JWT secret in `.env`.

Create the MySQL database and database user before running migrations.

```bash
alembic upgrade head
```

Download the all-MiniLM-L6-v2 embedding model:

```bash
python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2').save('models/embedding-model')"
```

Create a Super Admin account:

```bash
python create_super_admin.py
```

Start the backend:

```bash
uvicorn app.main:app --reload --reload-dir app
```

API documentation: http://127.0.0.1:8000/docs

### Frontend Setup

```bash
cd frontend
npm ci
npm run dev
```

Dashboard: http://localhost:5173

## Security

- Company-specific document isolation
- JWT-based authentication
- Argon2 password hashing
- Protected administrative endpoints
- Environment-based credential management

Sensitive credentials, company documents, downloaded models and vector database files are excluded from version control.

## Development Status

- [x] RAG pipeline
- [x] LLM integration
- [x] Multi-tenant document management
- [x] Document versioning
- [x] FastAPI backend
- [x] MySQL integration
- [x] Super Admin authentication
- [x] Super Admin Dashboard
- [x] Initial query rewriting
- [ ] WhatsApp Cloud API integration
- [ ] Customer usage analytics
- [ ] Subscription and payment management
- [ ] Company Admin Dashboard
- [ ] Final security and integration testing
- [ ] Production deployment

## Author

Abishake

B.Tech Artificial Intelligence and Data Science

## Project Status

Currently under active development.
