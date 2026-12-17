
from app.services.validator import validate_url
from app.services.url_service import create_short_url


def bulk_shorten_urls(urls, user_id):

    results = []

    for item in urls:

        if isinstance(item, str):
            original_url = item
            custom_alias = None

        elif isinstance(item, dict):
            original_url = item.get("url", "")
            custom_alias = item.get("custom_alias")

        else:
            results.append({
                "success": False,
                "error": "Each item must be a URL string or an object."
            })
            continue

        if not isinstance(original_url, str):
            results.append({
                "success": False,
                "error": "URL must be text."
            })
            continue

        original_url = original_url.strip()

        is_valid, error = validate_url(original_url)

        if not is_valid:
            results.append({
                "success": False,
                "original_url": original_url,
                "error": error
            })
            continue

        try:

            new_url = create_short_url(
                original_url,
                user_id,
                custom_alias=custom_alias
            )

            results.append({
                "success": True,
                "id": new_url.id,
                "original_url": new_url.original_url,
                "short_code": new_url.short_code
            })

        except ValueError as error:

            results.append({
                "success": False,
                "original_url": original_url,
                "error": str(error)
            })

        except Exception:

            from app.extensions import db
            db.session.rollback()

            results.append({
                "success": False,
                "original_url": original_url,
                "error": "Unable to shorten this URL."
            })

    return results
