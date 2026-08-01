from datetime import datetime
from app.extensions import db


class VaultDocument(db.Model):
    """
    Metadata + storage reference for a document uploaded to the
    Document Vault. Actual file bytes are stored on disk (local
    instance/uploads folder in dev; should be swapped for S3/Cloud
    storage in production) - only the path/reference is kept in DB.
    """
    __tablename__ = "vault_documents"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.String(36), db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    title = db.Column(db.String(150), nullable=False)
    category = db.Column(db.String(50), nullable=False, default="other")  # id_proof/certificate/medical/finance/other
    original_filename = db.Column(db.String(255), nullable=False)
    stored_filename = db.Column(db.String(255), nullable=False, unique=True)
    file_type = db.Column(db.String(20), nullable=False)  # extension
    file_size_bytes = db.Column(db.Integer, nullable=False, default=0)
    notes = db.Column(db.String(500), nullable=True)

    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "title": self.title,
            "category": self.category,
            "original_filename": self.original_filename,
            "file_type": self.file_type,
            "file_size_bytes": self.file_size_bytes,
            "notes": self.notes,
            "uploaded_at": self.uploaded_at.isoformat() if self.uploaded_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "download_url": f"/api/vault/{self.id}/download",
        }
