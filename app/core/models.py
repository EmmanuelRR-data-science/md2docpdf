import uuid
from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from app.core.db import Base


class User(Base):
    """Modelo de base de datos para registrar usuarios del sistema."""
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    email = Column(String(255), unique=True, index=True, nullable=False)
    name = Column(String(255), nullable=True)
    google_id = Column(String(255), unique=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    stripe_customer_id = Column(String(255), nullable=True)

    # Relaciones
    subscription = relationship(
        "Subscription",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan"
    )
    usage_logs = relationship(
        "UsageLog",
        back_populates="user",
        cascade="all, delete-orphan"
    )


class Subscription(Base):
    """Modelo para gestionar el estado de suscripción de cada usuario."""
    __tablename__ = "subscriptions"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        unique=True
    )
    status = Column(String(50), default="active", nullable=False)
    stripe_subscription_id = Column(String(255), unique=True, nullable=True)
    plan_type = Column(String(50), default="free", nullable=False)
    current_period_end = Column(DateTime, nullable=True)

    # Relación de vuelta al usuario
    user = relationship("User", back_populates="subscription")


class UsageLog(Base):
    """Auditoría de uso e historial de conversiones."""
    __tablename__ = "usage_logs"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False
    )
    format = Column(String(10), nullable=False)  # docx / pdf
    file_size = Column(Integer, nullable=False)  # bytes
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relación de vuelta al usuario
    user = relationship("User", back_populates="usage_logs")
