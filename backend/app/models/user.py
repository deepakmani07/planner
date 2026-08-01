"""
User model.

Stores core account data. Password is never stored in plaintext -
only its bcrypt hash. Other modules (planner, wellness, analytics)
are expected to reference users via a `user_id` foreign key without
modifying this model directly.
"""

import uuid
from datetime import datetime, timezone

from app.extensions import db, bcrypt


def _uuid():
    return str(uuid.uuid4())


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.String(36), primary_key=True, default=_uuid)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(255), nullable=False, unique=True, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    bio = db.Column(db.String(500), nullable=True)
    avatar_url = db.Column(db.String(500), nullable=True)

    is_active = db.Column(db.Boolean, nullable=False, default=True)
    is_email_verified = db.Column(db.Boolean, nullable=False, default=False)

    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    preferences = db.relationship(
        "UserPreferences",
        backref="user",
        uselist=False,
        cascade="all, delete-orphan",
    )

    # ---- password helpers -------------------------------------------------

    def set_password(self, raw_password: str):
        self.password_hash = bcrypt.generate_password_hash(raw_password).decode("utf-8")

    def check_password(self, raw_password: str) -> bool:
        if not self.password_hash:
            return False
        return bcrypt.check_password_hash(self.password_hash, raw_password)

    # ---- serialization ------------------------------------------------------

    def to_dict(self, include_preferences=False):
        data = {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "bio": self.bio,
            "avatar_url": self.avatar_url,
            "is_active": self.is_active,
            "is_email_verified": self.is_email_verified,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
        if include_preferences and self.preferences:
            data["preferences"] = self.preferences.to_dict()
        return data

    def __repr__(self):
        return f"<User {self.email}>"
