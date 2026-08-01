import os
import uuid

from flask import Blueprint, request, send_from_directory, current_app
from werkzeug.utils import secure_filename

from app.extensions import db
from app.models.vault import VaultDocument
from app.utils.wellness_responses import success_response, error_response
from app.utils.wellness_validators import ValidationError, validate_string_length, get_user_id

vault_bp = Blueprint("vault", __name__, url_prefix="/api/vault")

CATEGORIES = {"id_proof", "certificate", "medical", "finance", "education", "other"}


def _allowed_file(filename):
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    return ext in current_app.config["ALLOWED_UPLOAD_EXTENSIONS"], ext


def _ensure_upload_folder():
    folder = current_app.config["UPLOAD_FOLDER"]
    os.makedirs(folder, exist_ok=True)
    return folder


@vault_bp.route("", methods=["GET"])
def list_documents():
    try:
        user_id = get_user_id(request.args)
        query = VaultDocument.query.filter_by(user_id=user_id)
        category = request.args.get("category")
        if category:
            query = query.filter_by(category=category)
        docs = query.order_by(VaultDocument.uploaded_at.desc()).all()
        return success_response([d.to_dict() for d in docs])
    except Exception as e:
        return error_response(f"Failed to fetch documents: {e}", 500)


@vault_bp.route("/<int:doc_id>", methods=["GET"])
def get_document(doc_id):
    doc = VaultDocument.query.filter_by(id=doc_id, user_id=get_user_id()).first()
    if not doc:
        return error_response("Document not found.", 404)
    return success_response(doc.to_dict())


@vault_bp.route("", methods=["POST"])
def upload_document():
    """
    multipart/form-data upload.
    Fields: file (required), title (required), category, notes, user_id
    """
    try:
        if "file" not in request.files:
            return error_response("No file part in the request. Attach a file under the 'file' field.", 422)
        file = request.files["file"]
        if file.filename == "":
            return error_response("No file selected.", 422)

        allowed, ext = _allowed_file(file.filename)
        if not allowed:
            return error_response(
                f"File type '.{ext}' not allowed. Allowed types: "
                f"{', '.join(sorted(current_app.config['ALLOWED_UPLOAD_EXTENSIONS']))}",
                422,
            )

        user_id = get_user_id(request.form)
        title = validate_string_length(request.form.get("title", file.filename), "title", 1, 150)
        category = request.form.get("category", "other")
        if category not in CATEGORIES:
            return error_response(f"'category' must be one of: {', '.join(sorted(CATEGORIES))}.", 422)

        folder = _ensure_upload_folder()
        original_filename = secure_filename(file.filename)
        stored_filename = f"{uuid.uuid4().hex}_{original_filename}"
        filepath = os.path.join(folder, stored_filename)
        file.save(filepath)
        file_size = os.path.getsize(filepath)

        doc = VaultDocument(
            user_id=user_id,
            title=title,
            category=category,
            original_filename=original_filename,
            stored_filename=stored_filename,
            file_type=ext,
            file_size_bytes=file_size,
            notes=request.form.get("notes"),
        )
        db.session.add(doc)
        db.session.commit()
        return success_response(doc.to_dict(), "Document uploaded.", 201)
    except ValidationError as e:
        return error_response(str(e), 422)
    except Exception as e:
        db.session.rollback()
        return error_response(f"Failed to upload document: {e}", 500)


@vault_bp.route("/<int:doc_id>/download", methods=["GET"])
def download_document(doc_id):
    doc = VaultDocument.query.filter_by(id=doc_id, user_id=get_user_id()).first()
    if not doc:
        return error_response("Document not found.", 404)
    folder = _ensure_upload_folder()
    return send_from_directory(
        folder, doc.stored_filename, as_attachment=True, download_name=doc.original_filename
    )


@vault_bp.route("/<int:doc_id>", methods=["PUT"])
def update_document(doc_id):
    doc = VaultDocument.query.filter_by(id=doc_id, user_id=get_user_id()).first()
    if not doc:
        return error_response("Document not found.", 404)
    try:
        payload = request.get_json(force=True, silent=True) or {}
        if "title" in payload:
            doc.title = validate_string_length(payload["title"], "title", 1, 150)
        if "category" in payload:
            if payload["category"] not in CATEGORIES:
                return error_response(f"'category' must be one of: {', '.join(sorted(CATEGORIES))}.", 422)
            doc.category = payload["category"]
        if "notes" in payload:
            doc.notes = payload["notes"]
        db.session.commit()
        return success_response(doc.to_dict(), "Document updated.")
    except ValidationError as e:
        return error_response(str(e), 422)
    except Exception as e:
        db.session.rollback()
        return error_response(f"Failed to update document: {e}", 500)


@vault_bp.route("/<int:doc_id>", methods=["DELETE"])
def delete_document(doc_id):
    doc = VaultDocument.query.filter_by(id=doc_id, user_id=get_user_id()).first()
    if not doc:
        return error_response("Document not found.", 404)
    try:
        folder = _ensure_upload_folder()
        filepath = os.path.join(folder, doc.stored_filename)
        if os.path.exists(filepath):
            os.remove(filepath)
        db.session.delete(doc)
        db.session.commit()
        return success_response(None, "Document deleted.")
    except Exception as e:
        db.session.rollback()
        return error_response(f"Failed to delete document: {e}", 500)
