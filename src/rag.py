"""
Retrieval-Augmented Generation (RAG) assistant for the Music Recommender.

Retrieval step: reuse score_song() (genre/mood/energy/acousticness matching)
combined with keyword matching against the user's free-text question to pull
the most relevant songs out of the catalog.

Generation step: hand that retrieved context to an LLM and instruct it to
build its answer only from those songs, so the response is grounded in real
catalog data instead of the model's own guesses.
"""

import logging
import os
from typing import Dict, List, Tuple

try:
    from recommender import score_song  # running as a script (python3 src/main.py)
except ImportError:
    from src.recommender import score_song  # imported as a package (e.g. from tests)

try:
    import anthropic
except ImportError:  # pragma: no cover - exercised only when dependency missing
    anthropic = None

logger = logging.getLogger(__name__)

RETRIEVAL_MODEL = "claude-sonnet-5"
REQUEST_TIMEOUT_SECONDS = 30


def retrieve_relevant_songs(
    query: str, songs: List[Dict], user_prefs: Dict, k: int = 5
) -> List[Tuple[Dict, float, List[str]]]:
    """Rank songs by combining preference score with keyword overlap against the query."""
    if not query or not query.strip():
        logger.warning("retrieve_relevant_songs called with an empty query")
        return []
    if not songs:
        logger.warning("retrieve_relevant_songs called with an empty song catalog")
        return []

    query_words = query.lower().split()

    def keyword_score(song: Dict) -> int:
        haystack = f"{song['title']} {song['artist']} {song['genre']} {song['mood']}".lower()
        return sum(1 for word in query_words if word and word in haystack)

    scored = []
    for song in songs:
        pref_score, reasons = score_song(user_prefs, song)
        combined = pref_score + 2 * keyword_score(song)
        scored.append((song, combined, reasons))

    scored.sort(key=lambda entry: entry[1], reverse=True)
    top = scored[:k]
    logger.info("Retrieved %d songs for query %r", len(top), query)
    return top


def format_context(retrieved: List[Tuple[Dict, float, List[str]]]) -> str:
    """Turn retrieved songs into a plain-text context block for the prompt."""
    lines = []
    for song, _score, reasons in retrieved:
        reason_text = ", ".join(reasons) if reasons else "general catalog fit"
        lines.append(
            f'- "{song["title"]}" by {song["artist"]} '
            f'(genre={song["genre"]}, mood={song["mood"]}, energy={song["energy"]:.2f}, '
            f'acousticness={song["acousticness"]:.2f}) — {reason_text}'
        )
    return "\n".join(lines)


def build_prompt(query: str, user_prefs: Dict, context: str) -> str:
    return (
        "You are a music recommendation assistant.\n"
        f"User preferences: {user_prefs}\n"
        f'User question: "{query}"\n\n'
        "Retrieved catalog data (the ONLY songs you may recommend):\n"
        f"{context}\n\n"
        "Write a short, conversational answer to the user's question. "
        "Actively use the retrieved songs above to justify your answer — "
        "name specific songs/artists and cite the attributes that make them fit. "
        "Do not mention or invent any song that isn't listed above."
    )


def generate_rag_response(
    query: str, user_prefs: Dict, songs: List[Dict], k: int = 5
) -> Tuple[str, List[Tuple[Dict, float, List[str]]]]:
    """Run retrieval, then generate an LLM answer grounded in the retrieved songs.

    Never raises for the "expected" failure modes (no API key, missing
    dependency, API/network errors) — it falls back to demo mode or a clear
    error message instead, so the CLI stays usable end-to-end.
    """
    retrieved = retrieve_relevant_songs(query, songs, user_prefs, k)
    if not retrieved:
        answer = "No matching songs were found in the catalog for that question."
        logger.warning(answer)
        return answer, retrieved

    context = format_context(retrieved)
    prompt = build_prompt(query, user_prefs, context)

    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key or anthropic is None:
        if anthropic is None:
            logger.warning("anthropic package not installed; falling back to demo mode")
        else:
            logger.info("ANTHROPIC_API_KEY not set; falling back to demo mode")
        answer = (
            "[RAG demo mode: no ANTHROPIC_API_KEY set, so no LLM call was made.]\n"
            "This is the retrieved context that would have been sent to the model:\n"
            f"{context}\n"
            "Set ANTHROPIC_API_KEY and rerun to get a live generated answer."
        )
        return answer, retrieved

    try:
        client = anthropic.Anthropic(api_key=api_key, timeout=REQUEST_TIMEOUT_SECONDS)
        message = client.messages.create(
            model=RETRIEVAL_MODEL,
            max_tokens=400,
            messages=[{"role": "user", "content": prompt}],
        )
        answer = "".join(block.text for block in message.content if hasattr(block, "text"))
        logger.info("Generated RAG response (%d chars) for query %r", len(answer), query)
        return answer, retrieved
    except anthropic.AuthenticationError:
        logger.error("Anthropic API authentication failed; check ANTHROPIC_API_KEY")
        return "[RAG error: invalid ANTHROPIC_API_KEY. Check your credentials and try again.]", retrieved
    except anthropic.RateLimitError:
        logger.error("Anthropic API rate limit exceeded")
        return "[RAG error: rate limit exceeded. Please wait and try again.]", retrieved
    except anthropic.APIConnectionError as exc:
        logger.error("Anthropic API connection failed: %s", exc)
        return "[RAG error: could not reach the Anthropic API. Check your network connection.]", retrieved
    except anthropic.APIError as exc:
        logger.error("Anthropic API error: %s", exc)
        return f"[RAG error: the API returned an error ({exc}).]", retrieved
