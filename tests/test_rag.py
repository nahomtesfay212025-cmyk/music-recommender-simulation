import os

from src.rag import (
    build_prompt,
    format_context,
    generate_rag_response,
    retrieve_relevant_songs,
)

SONGS = [
    {
        "id": 1,
        "title": "Chill Lofi Loop",
        "artist": "Test Artist",
        "genre": "lofi",
        "mood": "chill",
        "energy": 0.4,
        "tempo_bpm": 80,
        "valence": 0.6,
        "danceability": 0.5,
        "acousticness": 0.9,
    },
    {
        "id": 2,
        "title": "Metal Workout Anthem",
        "artist": "Iron Test",
        "genre": "metal",
        "mood": "angry",
        "energy": 0.95,
        "tempo_bpm": 180,
        "valence": 0.4,
        "danceability": 0.6,
        "acousticness": 0.1,
    },
]

USER_PREFS = {
    "genre": "lofi",
    "mood": "chill",
    "energy": 0.4,
    "likes_acoustic": True,
}


def test_retrieve_relevant_songs_ranks_matching_song_first():
    results = retrieve_relevant_songs("something lofi to study to", SONGS, USER_PREFS, k=2)
    assert len(results) == 2
    assert results[0][0]["title"] == "Chill Lofi Loop"


def test_retrieve_relevant_songs_keyword_overlap_boosts_match():
    # With a neutral profile that doesn't strongly favor either song, the
    # keyword "workout" (only in the metal song's title) should tip ranking
    # toward it over a query with no keyword overlap at all.
    neutral_prefs = {"genre": "", "mood": "", "energy": None, "likes_acoustic": None}
    results = retrieve_relevant_songs("workout", SONGS, neutral_prefs, k=1)
    assert results[0][0]["title"] == "Metal Workout Anthem"


def test_retrieve_relevant_songs_handles_empty_query():
    assert retrieve_relevant_songs("", SONGS, USER_PREFS, k=3) == []
    assert retrieve_relevant_songs("   ", SONGS, USER_PREFS, k=3) == []


def test_retrieve_relevant_songs_handles_empty_catalog():
    assert retrieve_relevant_songs("anything", [], USER_PREFS, k=3) == []


def test_format_context_includes_song_attributes_and_reasons():
    retrieved = retrieve_relevant_songs("lofi chill", SONGS, USER_PREFS, k=1)
    context = format_context(retrieved)
    assert "Chill Lofi Loop" in context
    assert "genre=lofi" in context
    assert "matches favorite genre" in context


def test_build_prompt_grounds_model_in_retrieved_context_only():
    retrieved = retrieve_relevant_songs("lofi chill", SONGS, USER_PREFS, k=1)
    context = format_context(retrieved)
    prompt = build_prompt("What should I listen to?", USER_PREFS, context)
    assert context in prompt
    assert "ONLY" in prompt or "only" in prompt


def test_generate_rag_response_falls_back_to_demo_mode_without_api_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    answer, retrieved = generate_rag_response("lofi chill", USER_PREFS, SONGS, k=1)
    assert "demo mode" in answer.lower()
    assert len(retrieved) == 1


def test_generate_rag_response_handles_no_matching_songs():
    answer, retrieved = generate_rag_response("anything", USER_PREFS, [], k=3)
    assert retrieved == []
    assert "no matching songs" in answer.lower()
