
from app.services.bulk_service import bulk_shorten_urls
from app.services.api_key_service import (
    generate_api_key,
    get_user_from_api_key,
    revoke_api_key
)

from datetime import datetime, timezone
import io
from functools import wraps
from importlib import import_module

from flask import (
    Blueprint,
    request,
    jsonify,
    url_for,
    current_app,
    send_file,
    session,
    g
)

from sqlalchemy import or_
from sqlalchemy.exc import SQLAlchemyError

from app.extensions import db
from app.models.url import URL
from app.services.validator import validate_url
from app.services.url_service import (
    create_short_url,
    validate_custom_alias
)


api_bp = Blueprint("api", __name__, url_prefix="/api")


# --------------------------------------------------
# EXPIRATION DATE VALIDATION
# --------------------------------------------------

def parse_expiration_date(value):

    if value is None or value == "":
        return None

    if not isinstance(value, str):
        raise ValueError(
            "Expiration date must be a valid ISO 8601 string."
        )

    try:
        expiration = datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )

    except ValueError:
        raise ValueError(
            "Invalid expiration date. Use ISO 8601 format."
        )

    if expiration.tzinfo is None:
        raise ValueError(
            "Expiration date must include a timezone."
        )

    expiration = expiration.astimezone(timezone.utc)

    if expiration <= datetime.now(timezone.utc):
        raise ValueError(
            "Expiration date must be in the future."
        )

    return expiration.replace(tzinfo=None)


def format_expiration(value):

    if value is None:
        return None

    return value.isoformat() + "Z"


# --------------------------------------------------
# AUTHENTICATION
# --------------------------------------------------

def api_login_required(view):

    @wraps(view)
    def wrapped_view(*args, **kwargs):

        # Session-based authentication.
        if session.get("user_id"):

            g.api_user_id = session["user_id"]

            return view(*args, **kwargs)

        # API key authentication.
        authorization = request.headers.get(
            "Authorization", ""
        )

        if authorization.startswith("Bearer "):

            api_key = authorization[7:].strip()

            user = get_user_from_api_key(api_key)

            if user:

                g.api_user_id = user.id

                return view(*args, **kwargs)

        return jsonify({
            "success": False,
            "error": "Authentication required. Please log in or provide a valid API key."
        }), 401

    return wrapped_view


def session_login_required(view):

    @wraps(view)
    def wrapped_view(*args, **kwargs):

        if not session.get("user_id"):
            return jsonify({
                "success": False,
                "error": "Please log in to manage your API key."
            }), 401

        return view(*args, **kwargs)

    return wrapped_view


def get_current_user_id():

    return g.api_user_id


# --------------------------------------------------
# API KEY MANAGEMENT
# --------------------------------------------------

@api_bp.route("/api-key", methods=["POST"])
@session_login_required
def create_api_key():

    try:

        api_key = generate_api_key(
            session["user_id"]
        )

        return jsonify({
            "success": True,
            "message": "API key generated successfully. Save it now because it will only be shown once.",
            "api_key": api_key,
            "usage": "Authorization: Bearer YOUR_API_KEY"
        }), 201

    except Exception:

        db.session.rollback()

        current_app.logger.exception(
            "API key generation failed"
        )

        return jsonify({
            "success": False,
            "error": "Unable to generate API key."
        }), 500


@api_bp.route("/api-key", methods=["DELETE"])
@session_login_required
def delete_api_key():

    try:

        revoked = revoke_api_key(
            session["user_id"]
        )

        if not revoked:
            return jsonify({
                "success": False,
                "error": "No active API key found."
            }), 404

        return jsonify({
            "success": True,
            "message": "API key revoked successfully."
        }), 200

    except Exception:

        db.session.rollback()

        current_app.logger.exception(
            "API key revocation failed"
        )

        return jsonify({
            "success": False,
            "error": "Unable to revoke API key."
        }), 500


@api_bp.route("/api-key/status", methods=["GET"])
@session_login_required
def api_key_status():

    from app.models.user import User

    user = db.session.get(
        User,
        session["user_id"]
    )

    return jsonify({
        "success": True,
        "api_key_enabled": bool(
            user and user.api_key_hash
        )
    }), 200


# --------------------------------------------------
# GET USER-OWNED URL
# --------------------------------------------------

def get_owned_url(url_id):

    return URL.query.filter_by(
        id=url_id,
        user_id=get_current_user_id()
    ).first()


# --------------------------------------------------
# CREATE SHORT URL
# --------------------------------------------------

@api_bp.route("/shorten", methods=["POST"])
@api_login_required
def shorten_url():

    data = request.get_json(silent=True) or {}

    custom_alias = data.get("custom_alias")
    password = data.get("password")

    original_url = data.get("url", "")

    if not isinstance(original_url, str):
        return jsonify({
            "success": False,
            "error": "URL must be text."
        }), 400

    original_url = original_url.strip()

    is_valid, error = validate_url(original_url)

    if not is_valid:
        return jsonify({
            "success": False,
            "error": error
        }), 400

    if custom_alias is not None:

        if not isinstance(custom_alias, str):
            return jsonify({
                "success": False,
                "error": "Custom alias must be text."
            }), 400

        custom_alias = custom_alias.strip().lower()

        if custom_alias:

            is_valid_alias, alias_error = validate_custom_alias(
                custom_alias
            )

            if not is_valid_alias:
                return jsonify({
                    "success": False,
                    "error": alias_error
                }), 400

        else:
            custom_alias = None

    try:

        expires_at = parse_expiration_date(
            data.get("expires_at")
        )

    except ValueError as error:

        return jsonify({
            "success": False,
            "error": str(error)
        }), 400

    if password is not None and password != "":

        if not isinstance(password, str):
            return jsonify({
                "success": False,
                "error": "Password must be text."
            }), 400

        if len(password) < 4:
            return jsonify({
                "success": False,
                "error": "Password must contain at least 4 characters."
            }), 400

        if len(password) > 128:
            return jsonify({
                "success": False,
                "error": "Password cannot exceed 128 characters."
            }), 400

    else:
        password = None

    try:

        new_url = create_short_url(
            original_url,
            get_current_user_id(),
            custom_alias,
            expires_at,
            password
        )

        short_url = url_for(
            "main.redirect_to_original",
            short_code=new_url.short_code,
            _external=True
        )

        return jsonify({
            "success": True,
            "data": {
                "id": new_url.id,
                "original_url": new_url.original_url,
                "short_code": new_url.short_code,
                "short_url": short_url,
                "created_at": new_url.created_at.isoformat(),
                "click_count": new_url.click_count,
                "expires_at": format_expiration(
                    new_url.expires_at
                ),
                "is_password_protected": bool(
                    new_url.password_hash
                )
            }
        }), 201

    except ValueError as error:

        return jsonify({
            "success": False,
            "error": str(error)
        }), 409

    except RuntimeError as error:

        return jsonify({
            "success": False,
            "error": str(error)
        }), 500

    except SQLAlchemyError:

        db.session.rollback()

        current_app.logger.exception(
            "Database error while shortening URL"
        )

        return jsonify({
            "success": False,
            "error": "Database error. Please try again."
        }), 500


# --------------------------------------------------
# GET ALL USER URLS
# --------------------------------------------------

@api_bp.route("/urls", methods=["GET"])
@api_login_required
def get_urls():

    user_id = get_current_user_id()

    query = URL.query.filter_by(
        user_id=user_id
    )

    search = request.args.get(
        "search", ""
    ).strip()

    status = request.args.get(
        "status", "all"
    ).strip().lower()

    if search:

        query = query.filter(
            or_(
                URL.short_code.ilike(f"%{search}%"),
                URL.original_url.ilike(f"%{search}%")
            )
        )

    if status == "active":
        query = query.filter_by(is_active=True)

    elif status == "inactive":
        query = query.filter_by(is_active=False)

    page = request.args.get(
        "page", 1, type=int
    )

    per_page = request.args.get(
        "per_page", 10, type=int
    )

    page = max(page or 1, 1)
    per_page = min(max(per_page or 10, 1), 100)

    pagination = query.order_by(
        URL.created_at.desc()
    ).paginate(
        page=page,
        per_page=per_page,
        error_out=False
    )

    items = []

    for url in pagination.items:

        items.append({
            "id": url.id,
            "short_code": url.short_code,
            "original_url": url.original_url,
            "short_url": url_for(
                "main.redirect_to_original",
                short_code=url.short_code,
                _external=True
            ),
            "created_at": url.created_at.isoformat(),
            "click_count": url.click_count,
            "is_active": url.is_active,
            "expires_at": format_expiration(
                url.expires_at
            ),
            "is_password_protected": bool(
                url.password_hash
            )
        })

    return jsonify({
        "success": True,
        "data": items,
        "pagination": {
            "page": pagination.page,
            "per_page": pagination.per_page,
            "total": pagination.total,
            "pages": pagination.pages
        }
    }), 200


# --------------------------------------------------
# UPDATE ORIGINAL URL
# --------------------------------------------------

@api_bp.route("/urls/<int:url_id>", methods=["PATCH"])
@api_login_required
def update_url(url_id):

    url_record = get_owned_url(url_id)

    if not url_record:
        return jsonify({
            "success": False,
            "error": "URL not found."
        }), 404

    data = request.get_json(silent=True) or {}

    original_url = data.get("original_url", "")

    if not isinstance(original_url, str):
        return jsonify({
            "success": False,
            "error": "URL must be text."
        }), 400

    original_url = original_url.strip()

    is_valid, error = validate_url(original_url)

    if not is_valid:
        return jsonify({
            "success": False,
            "error": error
        }), 400

    try:

        url_record.original_url = original_url

        db.session.commit()

        return jsonify({
            "success": True,
            "message": "URL updated successfully."
        }), 200

    except SQLAlchemyError:

        db.session.rollback()

        return jsonify({
            "success": False,
            "error": "Unable to update URL."
        }), 500


# --------------------------------------------------
# ACTIVATE / DEACTIVATE URL
# --------------------------------------------------

@api_bp.route("/urls/<int:url_id>/status", methods=["PATCH"])
@api_login_required
def update_url_status(url_id):

    url_record = get_owned_url(url_id)

    if not url_record:
        return jsonify({
            "success": False,
            "error": "URL not found."
        }), 404

    data = request.get_json(silent=True) or {}

    is_active = data.get("is_active")

    if not isinstance(is_active, bool):
        return jsonify({
            "success": False,
            "error": "is_active must be true or false."
        }), 400

    try:

        url_record.is_active = is_active

        db.session.commit()

        return jsonify({
            "success": True,
            "message": "URL status updated successfully."
        }), 200

    except SQLAlchemyError:

        db.session.rollback()

        return jsonify({
            "success": False,
            "error": "Unable to update URL status."
        }), 500


# --------------------------------------------------
# DELETE URL
# --------------------------------------------------

@api_bp.route("/urls/<int:url_id>", methods=["DELETE"])
@api_login_required
def delete_url(url_id):

    url_record = get_owned_url(url_id)

    if not url_record:
        return jsonify({
            "success": False,
            "error": "URL not found."
        }), 404

    try:

        db.session.delete(url_record)

        db.session.commit()

        return jsonify({
            "success": True,
            "message": "URL deleted successfully."
        }), 200

    except SQLAlchemyError:

        db.session.rollback()

        return jsonify({
            "success": False,
            "error": "Unable to delete URL."
        }), 500


# --------------------------------------------------
# QR CODE GENERATION
# --------------------------------------------------

@api_bp.route("/urls/<int:url_id>/qr", methods=["GET"])
@api_login_required
def generate_qr(url_id):

    url_record = get_owned_url(url_id)

    if not url_record:
        return jsonify({
            "success": False,
            "error": "URL not found."
        }), 404

    try:

        qrcode = import_module("qrcode")

        short_url = url_for(
            "main.redirect_to_original",
            short_code=url_record.short_code,
            _external=True
        )

        qr = qrcode.QRCode(
            version=None,
            error_correction=qrcode.constants.ERROR_CORRECT_H,
            box_size=10,
            border=4
        )

        qr.add_data(short_url)
        qr.make(fit=True)

        image = qr.make_image(
            fill_color="black",
            back_color="white"
        )

        image_buffer = io.BytesIO()

        image.save(
            image_buffer,
            format="PNG"
        )

        image_buffer.seek(0)

        download = request.args.get(
            "download", "0"
        ) == "1"

        return send_file(
            image_buffer,
            mimetype="image/png",
            as_attachment=download,
            download_name=f"linkforge-{url_record.short_code}.png"
        )

    except ImportError:

        return jsonify({
            "success": False,
            "error": "QR code package is not installed."
        }), 500

    except Exception:

        current_app.logger.exception(
            "QR code generation failed"
        )

        return jsonify({
            "success": False,
            "error": "Unable to generate QR code."
        }), 500


# --------------------------------------------------
# BULK URL SHORTENING
# --------------------------------------------------

@api_bp.route("/bulk-shorten", methods=["POST"])
@api_login_required
def bulk_shorten():

    data = request.get_json(silent=True) or {}

    urls = data.get("urls")

    if not isinstance(urls, list) or not urls:
        return jsonify({
            "success": False,
            "error": "Provide a non-empty list of URLs."
        }), 400

    if len(urls) > 50:
        return jsonify({
            "success": False,
            "error": "You can shorten a maximum of 50 URLs per request."
        }), 400

    results = bulk_shorten_urls(
        urls,
        get_current_user_id()
    )

    for item in results:

        if item.get("success"):
            item["short_url"] = url_for(
                "main.redirect_to_original",
                short_code=item["short_code"],
                _external=True
            )

    successful = sum(
        1 for item in results if item.get("success")
    )

    failed = len(results) - successful

    return jsonify({
        "success": True,
        "message": "Bulk URL processing completed.",
        "summary": {
            "total": len(results),
            "successful": successful,
            "failed": failed
        },
        "data": results
    }), 200
