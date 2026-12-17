
from datetime import datetime, timedelta

from flask import Blueprint, jsonify, render_template, session
from sqlalchemy import func

from app.extensions import db
from app.models.url import URL
from app.models.click import Click
from app.routes.auth import login_required


analytics_bp = Blueprint("analytics", __name__)


@analytics_bp.route("/analytics", methods=["GET"])
@login_required
def analytics_page():
    return render_template("analytics.html")


@analytics_bp.route("/api/analytics/summary", methods=["GET"])
@login_required
def analytics_summary():

    user_id = session["user_id"]

    user_urls = URL.query.filter_by(user_id=user_id)

    total_links = user_urls.count()

    total_clicks = (
        db.session.query(
            func.coalesce(func.sum(URL.click_count), 0)
        )
        .filter(URL.user_id == user_id)
        .scalar()
    )

    active_links = user_urls.filter_by(is_active=True).count()
    inactive_links = total_links - active_links

    top_links = (
        user_urls
        .order_by(URL.click_count.desc())
        .limit(5)
        .all()
    )

    top_links_data = [
        {
            "short_code": url.short_code,
            "original_url": url.original_url,
            "click_count": url.click_count
        }
        for url in top_links
    ]

    today = datetime.utcnow().date()
    start_date = today - timedelta(days=6)

    daily_clicks = (
        db.session.query(
            func.date(Click.clicked_at).label("click_date"),
            func.count(Click.id).label("clicks")
        )
        .join(URL, Click.url_id == URL.id)
        .filter(
            URL.user_id == user_id,
            func.date(Click.clicked_at) >= start_date.isoformat()
        )
        .group_by(func.date(Click.clicked_at))
        .all()
    )

    daily_lookup = {
        str(row.click_date): row.clicks
        for row in daily_clicks
    }

    daily_data = []

    for day_offset in range(7):
        current_date = start_date + timedelta(days=day_offset)
        date_string = current_date.isoformat()

        daily_data.append({
            "date": date_string,
            "clicks": daily_lookup.get(date_string, 0)
        })

    return jsonify({
        "success": True,
        "data": {
            "total_links": total_links,
            "total_clicks": int(total_clicks or 0),
            "active_links": active_links,
            "inactive_links": inactive_links,
            "top_links": top_links_data,
            "daily_clicks": daily_data
        }
    }), 200
