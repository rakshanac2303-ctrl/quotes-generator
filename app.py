"""Flask application for QuoteVerse - Daily Inspiration Hub."""

from __future__ import annotations

import os
import random
from typing import Any

import requests
from flask import Flask, jsonify, render_template, request

from database import (
    clear_history,
    delete_quote,
    get_quotes,
    get_stats,
    init_db,
    save_quote,
    toggle_favorite,
)
from moods import (
    MOOD_CATEGORIES,
    MOOD_MAP,
    VALID_MOODS,
    classify_quote,
    get_fallback_quote,
)

DUMMYJSON_RANDOM_URL = "https://dummyjson.com/quotes/random"
DUMMYJSON_LIST_URL = "https://dummyjson.com/quotes"
API_TIMEOUT_SECONDS = 6


def _public_moods() -> list[dict[str, Any]]:
    """Return mood metadata safe for frontend consumption."""
    return [
        {
            "slug": m["slug"],
            "label": m["label"],
            "emoji": m["emoji"],
            "tagline": m["tagline"],
            "color": m["color"],
        }
        for m in MOOD_CATEGORIES
    ]


def _score_for_mood(quote_text: str, mood_slug: str) -> int:
    """Count keyword hits for a specific mood in a quote string."""
    keywords = MOOD_MAP[mood_slug]["keywords"]
    lowered = quote_text.lower()
    return sum(1 for kw in keywords if kw in lowered)


def fetch_quote_from_dummyjson(requested_mood: str = "all") -> dict[str, Any]:
    """Fetch a quote from DummyJSON API, optionally tailored to a mood.

    Falls back to a curated local quote only if DummyJSON cannot be reached.
    """
    try:
        if requested_mood not in VALID_MOODS:
            resp = requests.get(DUMMYJSON_RANDOM_URL, timeout=API_TIMEOUT_SECONDS)
            resp.raise_for_status()
            payload = resp.json()
            quote_text = str(payload.get("quote", "")).strip()
            author = str(payload.get("author", "Unknown")).strip() or "Unknown"
            if quote_text:
                return {
                    "api_id": payload.get("id"),
                    "quote": quote_text,
                    "author": author,
                    "mood": classify_quote(quote_text),
                    "source": "dummyjson",
                }
        else:
            # Fetch a random batch of 10 quotes from DummyJSON and pick one matching the mood
            resp = requests.get(
                f"{DUMMYJSON_RANDOM_URL}/10", timeout=API_TIMEOUT_SECONDS
            )
            resp.raise_for_status()
            batch = resp.json()
            candidates = batch if isinstance(batch, list) else [batch]

            matched = [
                q
                for q in candidates
                if isinstance(q, dict)
                and q.get("quote")
                and _score_for_mood(str(q["quote"]), requested_mood) > 0
            ]

            if not matched:
                # Try a larger slice from DummyJSON for better mood coverage
                skip = random.randint(0, 1200)
                list_resp = requests.get(
                    DUMMYJSON_LIST_URL,
                    params={"limit": 100, "skip": skip},
                    timeout=API_TIMEOUT_SECONDS,
                )
                list_resp.raise_for_status()
                quotes_list = list_resp.json().get("quotes", [])
                matched = [
                    q
                    for q in quotes_list
                    if isinstance(q, dict)
                    and q.get("quote")
                    and _score_for_mood(str(q["quote"]), requested_mood) > 0
                ]
                if matched:
                    chosen = random.choice(matched)
                    return {
                        "api_id": chosen.get("id"),
                        "quote": str(chosen["quote"]).strip(),
                        "author": str(chosen.get("author", "Unknown")).strip() or "Unknown",
                        "mood": requested_mood,
                        "source": "dummyjson",
                    }

            pool = matched if matched else [q for q in candidates if isinstance(q, dict) and q.get("quote")]
            if pool:
                chosen = random.choice(pool)
                return {
                    "api_id": chosen.get("id"),
                    "quote": str(chosen["quote"]).strip(),
                    "author": str(chosen.get("author", "Unknown")).strip() or "Unknown",
                    "mood": requested_mood,
                    "source": "dummyjson",
                }
    except (requests.RequestException, ValueError, KeyError):
        pass

    fallback = get_fallback_quote(requested_mood)
    fallback["source"] = "fallback"
    return fallback


def create_app() -> Flask:
    """Create and configure the Flask application."""
    app = Flask(__name__)
    init_db()

    @app.route("/")
    def index():
        return render_template(
            "index.html",
            moods=_public_moods(),
            active_page="dashboard",
        )

    @app.route("/history")
    def history():
        return render_template(
            "history.html",
            moods=_public_moods(),
            active_page="history",
        )

    @app.get("/api/moods")
    def api_moods():
        return jsonify({"moods": _public_moods()})

    @app.get("/api/stats")
    def api_stats():
        return jsonify({"stats": get_stats()})

    @app.route("/api/quotes/random", methods=["GET", "POST"])
    def api_random_quote():
        requested_mood = (
            request.args.get("mood")
            or (request.get_json(silent=True) or {}).get("mood")
            or "all"
        ).strip().lower()

        fetched = fetch_quote_from_dummyjson(requested_mood)
        saved = save_quote(
            quote=fetched["quote"],
            author=fetched["author"],
            mood=fetched["mood"],
            api_id=fetched.get("api_id"),
            source=fetched.get("source", "dummyjson"),
        )
        return jsonify({"quote": saved, "stats": get_stats()}), 200

    @app.get("/api/quotes")
    def api_list_quotes():
        search = request.args.get("q", "")
        mood = request.args.get("mood", "all").strip().lower()
        favorites_raw = request.args.get("favorites", "false").strip().lower()
        favorites_only = favorites_raw in {"1", "true", "yes"}
        sort = request.args.get("sort", "newest").strip().lower()

        limit_raw = request.args.get("limit")
        offset_raw = request.args.get("offset", "0")
        try:
            limit = int(limit_raw) if limit_raw is not None else None
            offset = int(offset_raw)
        except ValueError:
            return jsonify({"error": "Invalid pagination parameters"}), 400

        result = get_quotes(
            search=search,
            mood=mood,
            favorites_only=favorites_only,
            sort=sort,
            limit=limit,
            offset=offset,
        )
        return jsonify(
            {
                "items": result["items"],
                "total": result["total"],
                "stats": get_stats(),
            }
        )

    @app.patch("/api/quotes/<int:quote_id>/favorite")
    def api_toggle_favorite(quote_id: int):
        updated = toggle_favorite(quote_id)
        if not updated:
            return jsonify({"error": "Quote not found"}), 404
        return jsonify({"quote": updated, "stats": get_stats()})

    @app.delete("/api/quotes/<int:quote_id>")
    def api_delete_quote(quote_id: int):
        deleted = delete_quote(quote_id)
        if not deleted:
            return jsonify({"error": "Quote not found"}), 404
        return jsonify({"deleted": True, "stats": get_stats()})

    @app.delete("/api/quotes")
    def api_clear_quotes():
        keep_favs_raw = request.args.get("keep_favorites", "true").strip().lower()
        keep_favorites = keep_favs_raw not in {"0", "false", "no"}
        deleted_count = clear_history(keep_favorites=keep_favorites)
        return jsonify({"deleted_count": deleted_count, "stats": get_stats()})

    return app


app = create_app()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="127.0.0.1", port=port, debug=True)
