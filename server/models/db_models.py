import uuid
from datetime import datetime
from sqlalchemy import (
    Column,
    String,
    Text,
    Integer,
    Float,
    Boolean,
    DateTime,
    ForeignKey,
    JSON,
)
from sqlalchemy.orm import relationship
from database import Base


class UserModel(Base):
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    username = Column(String(128), unique=True, nullable=False, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(32), default="user", nullable=False)  # "admin" or "user"
    is_active = Column(Boolean, default=True, nullable=False)
    bio = Column(Text, nullable=True)
    avatar_url = Column(String(512), nullable=True)
    designation = Column(String(128), nullable=True)
    must_change_password = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    sessions = relationship("SessionModel", back_populates="user", cascade="all, delete-orphan")
    api_keys = relationship("ApiKeyModel", back_populates="user", cascade="all, delete-orphan")
    traces = relationship("RequestTraceModel", back_populates="user")


class ApiKeyModel(Base):
    __tablename__ = "api_keys"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    key_name = Column(String(128), nullable=False)
    key_prefix = Column(String(16), nullable=False)
    hashed_key = Column(String(255), nullable=False, index=True)
    is_active = Column(Boolean, default=True, nullable=False)
    monthly_budget_usd = Column(Float, nullable=True)  # None or <= 0 means unlimited
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    last_used_at = Column(DateTime, nullable=True)

    user = relationship("UserModel", back_populates="api_keys")


class RequestTraceModel(Base):
    __tablename__ = "request_traces"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    trace_id = Column(String(64), nullable=False, index=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    api_key_id = Column(String(36), nullable=True, index=True)
    session_id = Column(String(36), nullable=True, index=True)
    provider = Column(String(64), nullable=False)
    model = Column(String(128), nullable=False)
    intent = Column(String(64), default="chat", nullable=False)
    status = Column(String(32), default="ok", nullable=False)
    error_message = Column(Text, nullable=True)
    latency_ms = Column(Float, default=0.0, nullable=False)
    ttft_ms = Column(Float, default=0.0, nullable=False)
    prompt_tokens = Column(Integer, default=0, nullable=False)
    completion_tokens = Column(Integer, default=0, nullable=False)
    thinking_tokens = Column(Integer, default=0, nullable=False)
    total_tokens = Column(Integer, default=0, nullable=False)
    estimated_cost_usd = Column(Float, default=0.0, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)

    user = relationship("UserModel", back_populates="traces")


class SessionModel(Base):
    __tablename__ = "sessions"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    title = Column(String(255), nullable=False, default="New Chat")
    provider = Column(String(64), nullable=True, default="ollama")
    model = Column(String(128), nullable=True, default="qwen3.5:4b")
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    user = relationship("UserModel", back_populates="sessions")
    messages = relationship("MessageModel", back_populates="session", cascade="all, delete-orphan", order_by="MessageModel.created_at")


class MessageModel(Base):
    __tablename__ = "messages"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    session_id = Column(String(36), ForeignKey("sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    role = Column(String(32), nullable=False)  # user, assistant, system
    content = Column(Text, nullable=False, default="")
    thinking_content = Column(Text, nullable=True)
    reasoning = Column(Text, nullable=True)
    thinking_duration_ms = Column(Integer, default=0, nullable=False)
    attachments_json = Column(Text, nullable=True)  # JSON-encoded array of attachments
    sources_json = Column(Text, nullable=True)  # JSON-encoded array of web sources
    provider = Column(String(64), nullable=True)
    model = Column(String(128), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    session = relationship("SessionModel", back_populates="messages")
    metrics = relationship("MessageMetricsModel", back_populates="message", uselist=False, cascade="all, delete-orphan")


class MessageMetricsModel(Base):
    __tablename__ = "message_metrics"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    message_id = Column(String(36), ForeignKey("messages.id", ondelete="CASCADE"), nullable=False, unique=True)
    provider = Column(String(64), nullable=False)
    model = Column(String(128), nullable=False)
    prompt_tokens = Column(Integer, default=0, nullable=False)
    thinking_tokens = Column(Integer, default=0, nullable=False)
    completion_tokens = Column(Integer, default=0, nullable=False)
    tokens_per_sec = Column(Float, default=0.0, nullable=False)
    ttft_ms = Column(Float, default=0.0, nullable=False)
    total_duration_ms = Column(Float, default=0.0, nullable=False)

    message = relationship("MessageModel", back_populates="metrics")


class ProviderConfigModel(Base):
    __tablename__ = "provider_configs"

    provider_name = Column(String(64), primary_key=True)
    base_url = Column(String(255), nullable=False)
    is_enabled = Column(Boolean, default=True, nullable=False)
    auto_unload_minutes = Column(Integer, default=10, nullable=False)
    last_active_model = Column(String(128), nullable=True)


class UsageLedgerModel(Base):
    __tablename__ = "usage_ledger"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    request_id = Column(String(64), nullable=False, unique=True, index=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    api_key_id = Column(String(36), nullable=True, index=True)
    session_id = Column(String(36), nullable=True, index=True)
    provider = Column(String(64), nullable=False)
    model = Column(String(128), nullable=False)
    prompt_tokens = Column(Integer, default=0, nullable=False)
    completion_tokens = Column(Integer, default=0, nullable=False)
    total_tokens = Column(Integer, default=0, nullable=False)
    duration_ms = Column(Float, default=0.0, nullable=False)
    energy_j = Column(Float, default=0.0, nullable=False)
    idle_share_j = Column(Float, default=0.0, nullable=False)
    cost = Column(Float, default=0.0, nullable=False)
    tariff_snapshot = Column(Float, default=0.15, nullable=False)
    method = Column(String(16), nullable=False)  # "measured" or "estimated"
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)

    user = relationship("UserModel", foreign_keys=[user_id])


class OverheadPoolModel(Base):
    __tablename__ = "overhead_pool"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    idle_energy_j = Column(Float, default=0.0, nullable=False)
    idle_cost = Column(Float, default=0.0, nullable=False)
    idle_hours = Column(Float, default=0.0, nullable=False)
    last_calibrated_w = Column(Float, default=25.0, nullable=False)
    calibration_method = Column(String(16), default="estimated", nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)


class KnowledgeDocumentModel(Base):
    """Per-user uploaded document for RAG knowledge base."""
    __tablename__ = "knowledge_documents"

    id = Column(String, primary_key=True, index=True)
    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    filename = Column(String(512), nullable=False)
    content_type = Column(String(128), default="text/plain", nullable=False)
    char_count = Column(Integer, default=0, nullable=False)
    chunk_count = Column(Integer, default=0, nullable=False)
    parser_used = Column(String(64), default="native", nullable=False)  # "docling" | "native"
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)

    chunks = relationship("KnowledgeChunkModel", back_populates="document", cascade="all, delete-orphan")


class KnowledgeChunkModel(Base):
    """Embedded text chunk belonging to a KnowledgeDocumentModel."""
    __tablename__ = "knowledge_chunks"

    id = Column(String, primary_key=True, index=True)
    document_id = Column(String, ForeignKey("knowledge_documents.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    chunk_index = Column(Integer, nullable=False)
    content = Column(Text, nullable=False)
    embedding = Column(JSON, nullable=False)  # Float vector from EmbedCrate or deterministic fallback
    embedding_model = Column(String(128), default="BAAI/bge-small-en-v1.5", nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    document = relationship("KnowledgeDocumentModel", back_populates="chunks")


