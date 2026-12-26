# Multi-Tenant RAG System

An AI-powered, multi-tenant customer support SaaS platform that enables businesses to deliver intelligent, context-aware customer support using Retrieval-Augmented Generation (RAG) and Large Language Models (LLMs).

Each company operates with its own knowledge base, documents, customer interactions, and subscription while sharing a centralized application infrastructure.

## Key Features

- **Multi-Tenant Architecture:** Isolated company-specific knowledge bases and document retrieval.
- **Intelligent Customer Support:** Context-aware responses grounded in company documents using RAG and LLMs.
- **WhatsApp and Instagram:** Customers chat with each company's bot from its own number or account.
- **Semantic Search:** Vector-based retrieval using sentence embeddings and ChromaDB.
- **Query Processing:** LLM-assisted query rewriting and spelling correction.
- **Document Management:** Support for PDF, DOCX, TXT, CSV, and XLSX files.
- **Automatic Document Versioning:** Updated knowledge bases with active-version retrieval.
- **Failure Recovery:** Retry mechanisms for failed document processing and AI service errors.
- **Super Admin Dashboard:** Centralized company, document, subscription, and usage management.
- **Company Admin Dashboard:** Company-specific knowledge base and customer support management.
- **Usage Analytics:** Customer interaction statistics and service usage monitoring.
- **Subscription Management:** Subscription renewal, payment tracking, and automatic service restrictions upon expiry.
- **Secure Authentication:** JWT-based authentication, Argon2 password hashing, and role-based access control.

## Technology Stack

| Layer | Technologies |
| --- | --- |
| Programming Languages | Python, TypeScript, JavaScript |
| Frontend | React, Vite, Tailwind CSS |
| Backend | FastAPI, REST APIs, Uvicorn |
| Relational Database | MySQL, SQLAlchemy |
| Vector Database | ChromaDB |
| Embedding Model | all-MiniLM-L6-v2, Sentence Transformers |
| Large Language Model | Google Gemini |
| AI Model Platform | Hugging Face |
| Document Processing | PyMuPDF, python-docx, Pandas, OpenPyXL |
| Authentication | JWT, Argon2 |
| Database Migrations | Alembic |
| Version Control | Git, GitHub |

## System Architecture

```mermaid
flowchart TD
    A[Customer] --> B[Chatbot Interface]
    B --> C[FastAPI Backend]
    C --> D[Tenant Identification]
    D --> E[Subscription Validation]
    E --> F[Query Processing]
    F --> G[Embedding Generation]
    G --> H[Company-Specific Vector Retrieval]
    H --> I[Prompt Construction]
    I --> J[LLM Response Generation]
    J --> K[Customer Response]
    K --> B
    C --> L[(MySQL)]
    H --> M[(ChromaDB)]
    N[Super Admin Dashboard] --> O[FastAPI REST API]
    P[Company Admin Dashboard] --> O
    O --> L
    O --> Q[Document Processing Pipeline]
    Q --> M
```

## How It Works

1. A company is registered and assigned a unique company ID.
2. Company documents are uploaded, extracted, divided into chunks, converted into embeddings, and indexed in a company-specific vector collection.
3. A customer submits a question through the chatbot interface.
4. The backend identifies the associated company and validates its subscription.
5. The query is processed and converted into a vector embedding.
6. Relevant chunks are retrieved from the company's active document versions.
7. The retrieved context and customer question are passed to the LLM.
8. The generated answer is delivered to the customer.
9. Customer interaction and usage information is recorded for analytics.

When sufficient information is unavailable, the chatbot is designed to return a fallback response rather than generate unsupported company information.

## Document Processing Pipeline

```text
Document Upload
      |
Text Extraction
      |
Text Chunking
      |
Embedding Generation
      |
Vector Storage
      |
Semantic Retrieval
```

Document updates automatically create new versions. The previous active version remains available until the replacement is successfully processed and indexed.

## User Roles

### Super Admin

- Register and manage companies.
- Manage company documents and knowledge bases.
- Monitor document processing and failures.
- Monitor customer interactions and usage.
- Manage subscriptions and payments.
- Activate or restrict company services.
- Access platform-wide analytics.

### Company Admin

- Manage company-specific documents.
- Upload and update knowledge base information.
- Test chatbot responses.
- Monitor company-specific customer interactions.
- View usage analytics.
- View subscription status.

### Customer

- Interact with the AI chatbot.
- Receive company-specific responses.
- Access product information, company policies, and frequently asked questions.

## Subscription Management

The platform follows a subscription-based SaaS business model.

Each company has an independent subscription lifecycle, allowing businesses to use the platform through recurring subscription payments.

- Subscription activation and renewal.
- Payment tracking.
- Subscription expiry monitoring.
- Automatic chatbot access restrictions.
- Service reactivation after renewal.
- Independent subscription management for each company.

Expired subscriptions restrict chatbot access without deleting company documents or embeddings.

## Project Structure

```text
Multi-Tenant-RAG-System/
├── app/
│   ├── main.py          # FastAPI app and endpoints
│   ├── auth.py          # JWT, route guards and login
│   ├── security.py      # Password hashing
│   ├── companies.py     # Company registration
│   ├── channels.py      # WhatsApp and Instagram webhook and replies
│   ├── documents.py     # Upload, versioning and retry pipeline
│   ├── extraction.py    # File loading and text chunking
│   ├── rag.py           # Embeddings, vector search, prompts and answers
│   ├── llm.py           # Gemini client
│   ├── repository.py    # Database queries
│   ├── models.py        # SQLAlchemy models
│   ├── database.py      # Database connection
│   ├── storage.py       # Files and metadata on disk
│   └── config.py        # Paths and environment
├── docs/
├── frontend/
├── migrations/
├── scripts/             # One-off scripts
├── tests/
├── models/
├── storage/
├── vector_db/
├── logs/
├── manage.py            # Admin and debugging commands
├── pyproject.toml
├── uv.lock
├── requirements.txt
├── alembic.ini
├── .env.example
├── .gitignore
└── README.md
```

Runtime directories such as models, storage, logs, and vector_db are excluded from Git and configured locally.

## Installation and Setup

### Prerequisites

- Python 3.12
- [uv](https://docs.astral.sh/uv/)
- Node.js 22 (compatible with the project's Vite version)
- MySQL Server
- Git
- Gemini API Key

### 1. Clone the Repository

```bash
git clone https://github.com/abishake0604/a-Multi-Tenant-RAG-System..git
cd a-Multi-Tenant-RAG-System.
```

### 2. Install Backend Dependencies

```bash
uv sync
```

This creates `.venv` and installs the locked dependencies.

### 3. Configure Environment Variables

```bash
cp .env.example .env
```

Configure the Gemini API key, MySQL credentials, JWT signing secret, and other required application settings.

Generate a secure JWT secret:

```bash
uv run python -c "import secrets; print(secrets.token_hex(32))"
```

Never commit actual API keys, passwords, or signing secrets to GitHub.

### 4. Initialize MySQL Database

Create the MySQL database and a dedicated database user matching the environment configuration.

Apply database migrations:

```bash
uv run alembic upgrade head
```

### 5. Download the Embedding Model

```bash
uv run python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2').save('models/embedding-model')"
```

### 6. Create Super Admin Account

```bash
uv run python manage.py create-admin
```

`uv run python manage.py --help` lists the other commands: checking the connections, uploading, updating and retrying documents, and asking questions from the terminal.

### 7. Start the Backend

```bash
uv run uvicorn app.main:app --reload --reload-dir app
```

Backend URL:

http://127.0.0.1:8000

Swagger API Documentation:

http://127.0.0.1:8000/docs

### 8. Start the Frontend

Open a separate terminal:

```bash
cd frontend
npm ci
npm run dev
```

Dashboard URL:

http://localhost:5173

### 9. Connect WhatsApp and Instagram (optional)

Follow [docs/whatsapp-instagram.md](docs/whatsapp-instagram.md) to test the bot in a real chat.

## Security and Data Privacy

- Multi-tenant data isolation.
- Company-specific document retrieval.
- JWT-based authentication.
- Argon2 password hashing.
- Role-based access control.
- Protected administrative endpoints.
- Environment-based credential management.
- Subscription-based access enforcement.
- Document and file validation.
- Secure handling of customer information.

Sensitive credentials, company documents, downloaded AI models, and vector database files are excluded from version control.

## Testing

The project covers the following testing areas:

- Document extraction and processing.
- Text chunking and embedding generation.
- Semantic document retrieval.
- Document version management.
- Document processing failure recovery.
- Database operations.
- Authentication and authorization.
- API error handling.
- LLM response generation.
- Multi-tenant isolation.
- Subscription validation.
- Frontend functionality.

Backend tests (no MySQL, Gemini key or embedding model needed):

```bash
uv run pytest
```

Frontend checks:

```bash
cd frontend
npm run lint
npm run build
```

## Production Deployment

Production deployment requires:

- Secure HTTPS communication.
- Production-ready application server configuration.
- Persistent MySQL and vector database storage.
- Secure environment variable management.
- Database and document backups.
- Application monitoring and error logging.
- API rate limiting.

The local development commands are not intended for production deployment.

## Business Applications

The platform can be used across multiple industries:

- E-commerce businesses.
- Retail businesses.
- Educational institutions.
- Software companies.
- Service-based businesses.
- Product manufacturers.
- Customer support organizations.
- Small and medium-sized enterprises.

## Advantages

- Reduces repetitive customer support work.
- Enables 24/7 automated customer assistance.
- Provides company-specific AI responses.
- Supports multiple businesses through a centralized platform.
- Simplifies knowledge base updates.
- Supports recurring subscription-based business operations.
- Reduces dependence on manual customer support for routine queries.
- Provides a scalable foundation for AI-powered business applications.

## Author

**Abishake**

B.Tech Artificial Intelligence and Data Science

AI and Software Engineering

GitHub: [abishake0604](https://github.com/abishake0604)

---

Built using Artificial Intelligence, Retrieval-Augmented Generation, Large Language Models, and modern full-stack development technologies.
