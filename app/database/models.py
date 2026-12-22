from sqlalchemy import (
    String,
    Integer,
    BigInteger,
    DateTime,
    ForeignKey,
    UniqueConstraint,
    Boolean
)

from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    mapped_column,
    relationship
)

from datetime import datetime, timezone


def utc_now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Base(DeclarativeBase):
    pass


class Company(Base):

    __tablename__ = "companies"

    company_id: Mapped[str] = mapped_column(
        String(40), primary_key=True
    )

    company_name: Mapped[str] = mapped_column(
        String(100), nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(20), default="active"
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=utc_now
    )

    documents: Mapped[list["Document"]] = relationship(
        back_populates="company"
    )


class Document(Base):

    __tablename__ = "documents"

    document_id: Mapped[str] = mapped_column(
        String(36), primary_key=True
    )

    company_id: Mapped[str] = mapped_column(
        String(40),
        ForeignKey("companies.company_id"),
        nullable=False,
        index=True
    )

    active_version: Mapped[int | None] = mapped_column(
        Integer, nullable=True
    )

    status: Mapped[str] = mapped_column(
        String(30), default="pending_processing"
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=utc_now
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=utc_now,
        onupdate=utc_now
    )

    company: Mapped["Company"] = relationship(
        back_populates="documents"
    )

    versions: Mapped[list["DocumentVersion"]] = relationship(
        back_populates="document"
    )


class DocumentVersion(Base):

    __tablename__ = "document_versions"

    __table_args__ = (
        UniqueConstraint(
            "document_id",
            "version",
            name="uq_document_version"
        ),
    )

    id: Mapped[int] = mapped_column(
        BigInteger,
        primary_key=True,
        autoincrement=True
    )

    document_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("documents.document_id"),
        nullable=False
    )

    version: Mapped[int] = mapped_column(
        Integer, nullable=False
    )

    original_name: Mapped[str] = mapped_column(
        String(255), nullable=False
    )

    stored_name: Mapped[str] = mapped_column(
        String(255), nullable=False
    )

    file_type: Mapped[str] = mapped_column(
        String(10), nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(30), default="pending_processing"
    )

    character_count: Mapped[int | None] = mapped_column(
        Integer, nullable=True
    )

    chunk_count: Mapped[int | None] = mapped_column(
        Integer, nullable=True
    )

    embedding_count: Mapped[int | None] = mapped_column(
        Integer, nullable=True
    )

    failed_stage: Mapped[str | None] = mapped_column(
        String(30), nullable=True
    )

    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime, default=utc_now
    )

    processed_at: Mapped[datetime | None] = mapped_column(
        DateTime, nullable=True
    )

    indexed_at: Mapped[datetime | None] = mapped_column(
        DateTime, nullable=True
    )

    failed_at: Mapped[datetime | None] = mapped_column(
        DateTime, nullable=True
    )

    recovered_at: Mapped[datetime | None] = mapped_column(
        DateTime, nullable=True
    )

    document: Mapped["Document"] = relationship(
        back_populates="versions"
    )



class User(Base):

    __tablename__ = "users"

    user_id: Mapped[str] = mapped_column(
        String(40),
        primary_key=True
    )

    full_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False
    )

    password_hash: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    role: Mapped[str] = mapped_column(
        String(30),
        nullable=False
    )

    company_id: Mapped[str | None] = mapped_column(
        String(40),
        ForeignKey("companies.company_id"),
        nullable=True,
        index=True
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=utc_now
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=utc_now,
        onupdate=utc_now
    )