"""Run the app without MySQL, Gemini or the real embedding model.

Each test gets an empty in-memory SQLite database and temporary storage. The
fakes are installed before any app module is imported.
"""
import hashlib
import os
import re
import sys
import tempfile
import types
from pathlib import Path

import numpy as np
import pytest
import sqlalchemy
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.pool import StaticPool

os.environ.update(
    JWT_SECRET_KEY="test-secret-" * 4,
    JWT_ALGORITHM="HS256",
    JWT_EXPIRATION_MINUTES="60",
    GEMINI_API_KEY="test",
    GEMINI_MODEL="test",
)


class FakeEmbeddingModel:
    """Counts words into buckets, so texts sharing words are close together."""

    def __init__(self, *args, **kwargs):
        pass

    def encode(self, texts, **kwargs):
        vectors = np.zeros((len(texts), 256))
        for vector, text in zip(vectors, texts):
            for word in re.findall(r"\w+", text.lower()):
                vector[int(hashlib.md5(word.encode()).hexdigest(), 16) % 256] += 1
            vector /= np.linalg.norm(vector) or 1
        return vectors


sentence_transformers = types.ModuleType("sentence_transformers")
sentence_transformers.SentenceTransformer = FakeEmbeddingModel
sys.modules["sentence_transformers"] = sentence_transformers


@compiles(sqlalchemy.BigInteger, "sqlite")
def sqlite_big_integer(*args, **kwargs):
    return "INTEGER"  # SQLite only autoincrements INTEGER primary keys


from app import config  # noqa: E402

TEMP_DIR = Path(tempfile.mkdtemp(prefix="rag-tests-"))
config.STORAGE_DIR = TEMP_DIR / "storage"
config.VECTOR_DB_DIR = TEMP_DIR / "vector_db"
config.LOG_DIR = TEMP_DIR / "logs"

from app import database, llm, storage  # noqa: E402
from app.models import Base  # noqa: E402


@pytest.fixture(autouse=True)
def isolated_app(tmp_path, monkeypatch):
    engine = sqlalchemy.create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    database.SessionLocal.configure(bind=engine)

    monkeypatch.setattr(storage, "STORAGE_DIR", tmp_path / "storage")
    monkeypatch.setattr(llm.time, "sleep", lambda seconds: None)
    monkeypatch.setattr(llm, "generate_response", lambda *args, **kwargs: "An answer")
    yield
    engine.dispose()


@pytest.fixture
def db():
    with database.SessionLocal() as session:
        yield session


@pytest.fixture
def company_id():
    from app.companies import register_company

    return register_company("Test Company")["company_id"]


@pytest.fixture
def fixtures():
    return Path(__file__).parent / "fixtures"
