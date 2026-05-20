from datetime import datetime, date
from typing import Optional

from sqlalchemy import (
    BigInteger, Boolean, Date, DateTime, ForeignKey, Integer, String, Text, func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base

# SQLite only honors AUTOINCREMENT on plain INTEGER PKs; Postgres is happy with BIGINT.
# This variant gives BIGINT on Postgres, INTEGER on SQLite — works for both.
BigIntPK = BigInteger().with_variant(Integer(), "sqlite")


class Upload(Base):
    __tablename__ = "uploads"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    filename: Mapped[str] = mapped_column(Text)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    uploaded_by: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    row_count: Mapped[int] = mapped_column(Integer)
    date_range_start: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    date_range_end: Mapped[Optional[date]] = mapped_column(Date, nullable=True)

    companies: Mapped[list["UploadCompany"]] = relationship(
        back_populates="upload", cascade="all, delete-orphan",
    )


class UploadCompany(Base):
    __tablename__ = "upload_companies"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    upload_id: Mapped[int] = mapped_column(
        BigIntPK, ForeignKey("uploads.id", ondelete="CASCADE"), index=True,
    )
    company_name: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    country: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    domain: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    cache_key: Mapped[Optional[str]] = mapped_column(Text, nullable=True, index=True)
    pages: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    sessions: Mapped[int] = mapped_column(Integer, default=0)
    first_visit: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    last_visit: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    industry: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    category: Mapped[str] = mapped_column(String(20), index=True)
    method: Mapped[str] = mapped_column(String(20))

    upload: Mapped["Upload"] = relationship(back_populates="companies")


class ClassificationCache(Base):
    __tablename__ = "classification_cache"

    cache_key: Mapped[str] = mapped_column(Text, primary_key=True)
    industry: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    category: Mapped[str] = mapped_column(String(20))
    method: Mapped[str] = mapped_column(String(20))
    last_company_name: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    overridden: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class HospitalityKeyword(Base):
    __tablename__ = "hospitality_keywords"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    pattern: Mapped[str] = mapped_column(Text, unique=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
