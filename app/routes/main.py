
from datetime import datetime, timezone

from flask import (
    Blueprint,
    render_template,
    jsonify,
    abort,
    redirect,
    request
)

from app.extensions import db
from app.models.url import URL
from app.models.click import Click
from app.routes.auth import login_required
from app.services.security_service import verify_link_password


main_bp = Blueprint("main", __name__)


@main_bp.route("/", methods=["GET"])
def home():
    return render_template("index.html")


@main_bp.route("/dashboard", methods=["GET"])
@login_required
def dashboard():
    return render_template("dashboard.html")


@main_bp.route("/health", methods=["GET"])
def health():
    return jsonify({
        "status": "healthy",
        "application": "LinkForge"
    }), 200


def record_click_and_redirect(url_record):

    try:
        click_record = Click(
            url_id=url_record.id,
            ip_address=request.remote_addr,
            user_agent=request.headers.get("User-Agent", "")[:512],
            referrer=request.referrer
        )

        url_record.click_count += 1

        db.session.add(click_record)
        db.session.commit()

        return redirect(url_record.original_url, code=302)

    except Exception:
        db.session.rollback()
        raise


@main_bp.route("/<string:short_code>", methods=["GET", "POST"])
def redirect_to_original(short_code):

    url_record = URL.query.filter_by(
        short_code=short_code
    ).first()

    if not url_record:
        abort(404, description="Short URL not found.")

    if not url_record.is_active:
        abort(410, description="This short URL is inactive.")

    current_time = datetime.now(timezone.utc).replace(tzinfo=None)

    if (
        url_record.expires_at is not None
        and url_record.expires_at <= current_time
    ):
        url_record.is_active = False
        db.session.commit()

        abort(410, description="This short URL has expired.")

    # Password-protected link.
    if url_record.password_hash:

        if request.method == "GET":
            return render_template(
                "password.html",
                short_code=short_code,
                error=None
            )

        password = request.form.get("password", "")

        if not verify_link_password(
            password,
            url_record.password_hash
        ):
            return render_template(
                "password.html",
                short_code=short_code,
                error="Incorrect password. Please try again."
            ), 401

    # Normal links and correctly authenticated protected links.
    return record_click_and_redirect(url_record)
