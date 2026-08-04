"""
Command line runner for the Music Recommender Simulation.

This file helps you quickly run and test your recommender.

You will implement the functions in recommender.py:
- load_songs
- score_song
- recommend_songs
"""

import argparse
import logging
import os
import sys

from recommender import load_songs, recommend_songs
from rag import generate_rag_response

logger = logging.getLogger(__name__)


def configure_logging(log_level: str) -> None:
    """Log to both the console and logs/app.log so runs are traceable after the fact."""
    log_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "logs")
    os.makedirs(log_dir, exist_ok=True)
    log_path = os.path.join(log_dir, "app.log")

    logging.basicConfig(
        level=getattr(logging, log_level.upper(), logging.INFO),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[
            logging.FileHandler(log_path),
            logging.StreamHandler(sys.stderr),
        ],
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Music Recommender Simulation")
    parser.add_argument(
        "--ask",
        metavar="QUESTION",
        help="Ask the RAG assistant a free-text question about what to listen to",
    )
    parser.add_argument(
        "--data",
        default="data/songs.csv",
        metavar="PATH",
        help="Path to the song catalog CSV (default: data/songs.csv)",
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Logging verbosity (default: INFO)",
    )
    args = parser.parse_args()
    configure_logging(args.log_level)

    try:
        songs = load_songs(args.data)
    except FileNotFoundError as exc:
        logger.error(str(exc))
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)

    if not songs:
        logger.error("No songs available to recommend; exiting")
        print(f"Error: no valid songs were loaded from '{args.data}'.", file=sys.stderr)
        sys.exit(1)

    # Starter example profile
    user_prefs = {
        "genre": "lofi",
        "mood": "chill",
        "energy": 0.35,
        "likes_acoustic": True,
    }

    recommendations = recommend_songs(user_prefs, songs, k=5)

    print("\n" + "=" * 50)
    print(f"Top {len(recommendations)} Recommendations")
    print("=" * 50)
    for rank, (song, score, explanation) in enumerate(recommendations, start=1):
        print(f"\n{rank}. {song['title']}  (Score: {score:.2f})")
        print(f"   Because: {explanation}")
    print()

    question = args.ask or "What should I listen to while studying tonight?"
    print("=" * 50)
    print("RAG Assistant")
    print("=" * 50)
    print(f"Q: {question}\n")
    answer, retrieved = generate_rag_response(question, user_prefs, songs, k=5)
    print("Retrieved songs used as context:")
    for song, score, _reasons in retrieved:
        print(f"  - {song['title']} by {song['artist']} (score={score:.2f})")
    print(f"\nA: {answer}\n")
    logger.info("Run complete")


if __name__ == "__main__":
    main()
