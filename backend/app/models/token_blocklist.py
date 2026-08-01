"""
TokenBlocklist model.

Flask-JWT-Extended does not persist revoked tokens by default, so on
logout we store the token's unique identifier (jti) here. The
@jwt.token_in_blocklist_loader callback (registered in app/__init__.py)
checks this table on every protected request.
"""

from datetime import datetime, timezone

from app.extensions import db


class TokenBlocklist(db.Model):
    __tablename__ = "token_blocklist"

    id = db.Column(db.Integer, primary_key=True)
    jti = db.Column(db.String(36), nullable=False, index=True, unique=True)
    token_type = db.Column(db.String(10), nullable=False)  # access | refresh
    user_id = db.Column(db.String(36), db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def __repr__(self):
        return f"<TokenBlocklist jti={self.jti}>"
