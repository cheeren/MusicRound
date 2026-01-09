"""
Match songs to Spotify track IDs.
Reads from data/songs_unique.json
Outputs to data/songs_with_spotify.json

Requires SPOTIFY_CLIENT_ID and SPOTIFY_CLIENT_SECRET in .env file.
"""

import json
import os
import time
from pathlib import Path

from dotenv import load_dotenv
import spotipy
from spotipy.oauth2 import SpotifyClientCredentials
from tqdm import tqdm

# Load environment variables from .env file
load_dotenv()

INPUT_FILE = Path(__file__).parent.parent / "data" / "songs_unique.json"
OUTPUT_FILE = Path(__file__).parent.parent / "data" / "songs_with_spotify.json"

# Rate limiting - Spotify allows ~180 requests per minute for search
REQUESTS_PER_SECOND = 2
DELAY_BETWEEN_REQUESTS = 1.0 / REQUESTS_PER_SECOND


def get_spotify_client() -> spotipy.Spotify:
    """Create an authenticated Spotify client."""
    client_id = os.getenv("SPOTIFY_CLIENT_ID")
    client_secret = os.getenv("SPOTIFY_CLIENT_SECRET")

    if not client_id or not client_secret:
        raise ValueError(
            "Missing Spotify credentials. "
            "Please set SPOTIFY_CLIENT_ID and SPOTIFY_CLIENT_SECRET in .env file. "
            "See .env.example for reference."
        )

    auth_manager = SpotifyClientCredentials(
        client_id=client_id,
        client_secret=client_secret,
    )

    return spotipy.Spotify(auth_manager=auth_manager)


def search_track(sp: spotipy.Spotify, title: str, artist: str) -> dict | None:
    """
    Search for a track on Spotify.
    Returns track info dict or None if not found.
    """
    # Build search query
    query = f"track:{title} artist:{artist}"

    try:
        results = sp.search(q=query, type="track", limit=5)
        tracks = results.get("tracks", {}).get("items", [])

        if not tracks:
            # Try a simpler search without the field prefixes
            query = f"{title} {artist}"
            results = sp.search(q=query, type="track", limit=5)
            tracks = results.get("tracks", {}).get("items", [])

        if tracks:
            # Return the first (most relevant) result
            track = tracks[0]
            return {
                "spotify_id": track["id"],
                "spotify_uri": track["uri"],
                "preview_url": track.get("preview_url"),  # 30-second preview
                "popularity": track.get("popularity", 0),
                "album": track["album"]["name"],
                "album_art": track["album"]["images"][0]["url"] if track["album"]["images"] else None,
            }

    except Exception as e:
        print(f"Error searching for '{title}' by {artist}: {e}")

    return None


def main():
    # Load unique songs
    with open(INPUT_FILE, "r") as f:
        songs = json.load(f)

    print(f"Loaded {len(songs)} unique songs")
    print("Matching to Spotify tracks...")
    print()

    # Initialize Spotify client
    sp = get_spotify_client()

    # Match each song
    matched = 0
    unmatched = []

    for song in tqdm(songs, desc="Matching songs"):
        result = search_track(sp, song["title"], song["artist"])

        if result:
            song.update(result)
            matched += 1
        else:
            unmatched.append(f"{song['title']} - {song['artist']}")

        # Rate limiting
        time.sleep(DELAY_BETWEEN_REQUESTS)

    # Save results
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_FILE, "w") as f:
        json.dump(songs, f, indent=2)

    # Print summary
    print()
    print("=" * 60)
    print("SPOTIFY MATCHING RESULTS")
    print("=" * 60)
    print()
    print(f"Total songs: {len(songs)}")
    print(f"Matched: {matched} ({100*matched/len(songs):.1f}%)")
    print(f"Unmatched: {len(unmatched)}")

    if unmatched:
        print()
        print("Unmatched songs (first 20):")
        for song in unmatched[:20]:
            print(f"  - {song}")
        if len(unmatched) > 20:
            print(f"  ... and {len(unmatched) - 20} more")

    print()
    print(f"Saved to: {OUTPUT_FILE}")

    # Count songs with preview URLs (important for non-Premium users)
    with_preview = sum(1 for s in songs if s.get("preview_url"))
    print()
    print(f"Songs with 30-second preview available: {with_preview} ({100*with_preview/len(songs):.1f}%)")


if __name__ == "__main__":
    main()
