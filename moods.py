"""Mood categories, keyword classification, and offline fallback quotes for QuoteVerse."""

from __future__ import annotations

import hashlib
import random
from typing import Any

MOOD_CATEGORIES: list[dict[str, Any]] = [
    {
        "slug": "motivation",
        "label": "Motivation",
        "emoji": "🔥",
        "tagline": "Fuel your ambition & drive",
        "color": "#ff6b4a",
        "keywords": [
            "success", "achieve", "goal", "action", "work", "effort", "dream",
            "ambition", "great", "start", "begin", "do", "future", "win",
            "excellence", "purpose", "determined", "focus", "hustle", "build",
            "create", "opportunity", "impossible", "possible", "believe",
        ],
    },
    {
        "slug": "wisdom",
        "label": "Wisdom",
        "emoji": "🦉",
        "tagline": "Timeless insight & clarity",
        "color": "#6366f1",
        "keywords": [
            "wisdom", "wise", "knowledge", "learn", "truth", "mind", "think",
            "thought", "understand", "know", "experience", "reason", "question",
            "answer", "philosophy", "life", "world", "time", "fool", "listen",
            "speak", "words", "lesson", "teacher", "educat",
        ],
    },
    {
        "slug": "happiness",
        "label": "Happiness",
        "emoji": "☀️",
        "tagline": "Joy, gratitude & positivity",
        "color": "#f59e0b",
        "keywords": [
            "happy", "happiness", "joy", "smile", "laugh", "grateful", "gratitude",
            "love", "kind", "kindness", "friend", "good", "bright", "sun",
            "cheer", "delight", "bliss", "enjoy", "celebrate", "heart", "warm",
            "hope", "optimis",
        ],
    },
    {
        "slug": "calm",
        "label": "Calm",
        "emoji": "🌿",
        "tagline": "Peace, balance & mindfulness",
        "color": "#10b981",
        "keywords": [
            "peace", "calm", "quiet", "silence", "still", "breathe", "gentle",
            "patience", "patient", "serene", "tranquil", "rest", "present",
            "moment", "nature", "soul", "balance", "harmony", "soft", "flow",
            "mindful", "let go", "accept",
        ],
    },
    {
        "slug": "resilience",
        "label": "Resilience",
        "emoji": "⛰️",
        "tagline": "Strength through challenges",
        "color": "#ec4899",
        "keywords": [
            "strength", "strong", "courage", "brave", "fear", "fail", "failure",
            "fall", "rise", "hard", "difficult", "struggle", "pain", "storm",
            "overcome", "endure", "persevere", "persist", "adversity", "fight",
            "battle", "stand", "scar", "mistake", "obstacle",
        ],
    },
    {
        "slug": "creativity",
        "label": "Creativity",
        "emoji": "✨",
        "tagline": "Wonder, art & bold ideas",
        "color": "#06b6d4",
        "keywords": [
            "create", "creativity", "art", "artist", "imagine", "imagination",
            "music", "beauty", "beautiful", "wonder", "curious", "curiosity",
            "invent", "design", "vision", "color", "story", "write", "poem",
            "poetry", "magic", "inspire", "inspiration", "original", "different",
        ],
    },
]

MOOD_MAP: dict[str, dict[str, Any]] = {m["slug"]: m for m in MOOD_CATEGORIES}
VALID_MOODS: set[str] = set(MOOD_MAP.keys())

# Curated fallback quotes used only if the external DummyJSON API is unreachable.
FALLBACK_QUOTES: list[dict[str, Any]] = [
    {
        "api_id": None,
        "quote": "The secret of getting ahead is getting started.",
        "author": "Mark Twain",
        "mood": "motivation",
    },
    {
        "api_id": None,
        "quote": "Knowing yourself is the beginning of all wisdom.",
        "author": "Aristotle",
        "mood": "wisdom",
    },
    {
        "api_id": None,
        "quote": "Happiness is not something ready made. It comes from your own actions.",
        "author": "Dalai Lama",
        "mood": "happiness",
    },
    {
        "api_id": None,
        "quote": "Within you, there is a stillness and a sanctuary to which you can retreat at any time.",
        "author": "Hermann Hesse",
        "mood": "calm",
    },
    {
        "api_id": None,
        "quote": "It does not matter how slowly you go as long as you do not stop.",
        "author": "Confucius",
        "mood": "resilience",
    },
    {
        "api_id": None,
        "quote": "Creativity is intelligence having fun.",
        "author": "Albert Einstein",
        "mood": "creativity",
    },
]


def classify_quote(quote_text: str) -> str:
    """Assign the best-matching mood slug to a quote using keyword scoring."""
    lowered = quote_text.lower()
    scores: dict[str, int] = {}

    for mood in MOOD_CATEGORIES:
        score = sum(1 for kw in mood["keywords"] if kw in lowered)
        if score > 0:
            scores[mood["slug"]] = score

    if scores:
        # Pick highest scoring mood (deterministic tie-break via order in MOOD_CATEGORIES)
        return max(scores, key=lambda slug: scores[slug])

    # Deterministic fallback across moods based on quote content hash
    digest = int(hashlib.sha256(lowered.encode("utf-8")).hexdigest(), 16)
    return MOOD_CATEGORIES[digest % len(MOOD_CATEGORIES)]["slug"]


def get_fallback_quote(mood: str = "all") -> dict[str, Any]:
    """Return a fallback quote matching the requested mood when offline."""
    if mood in VALID_MOODS:
        matching = [q for q in FALLBACK_QUOTES if q["mood"] == mood]
        if matching:
            return dict(random.choice(matching))
    return dict(random.choice(FALLBACK_QUOTES))
