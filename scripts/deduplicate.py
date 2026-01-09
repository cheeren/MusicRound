"""
Deduplicate Billboard data and provide analysis.
Reads from data/billboard_raw.json
Outputs to data/songs_unique.json
"""

import json
from collections import defaultdict
from pathlib import Path

import pandas as pd

INPUT_FILE = Path(__file__).parent.parent / "data" / "billboard_raw.json"
OUTPUT_FILE = Path(__file__).parent.parent / "data" / "songs_unique.json"


def normalize_string(s: str) -> str:
    """Normalize a string for comparison (lowercase, strip whitespace)."""
    return s.lower().strip()


def create_song_key(title: str, artist: str) -> str:
    """Create a unique key for a song based on title and artist."""
    # This is a simple approach - may need refinement for edge cases like:
    # - "Featuring" vs "Feat." vs "&"
    # - Remastered versions
    # - Cover versions by different artists
    return f"{normalize_string(title)}|{normalize_string(artist)}"


def main():
    # Load raw data
    with open(INPUT_FILE, "r") as f:
        raw_songs = json.load(f)

    print(f"Loaded {len(raw_songs)} total entries from Billboard charts")
    print()

    # Convert to DataFrame for easier analysis
    df = pd.DataFrame(raw_songs)

    # Create normalized key for deduplication
    df["song_key"] = df.apply(
        lambda row: create_song_key(row["title"], row["artist"]), axis=1
    )

    # Group by song_key to find duplicates
    song_groups = df.groupby("song_key")

    # Build unique songs list with metadata about their chart appearances
    unique_songs = []
    for song_key, group in song_groups:
        # Take the first occurrence's title/artist (preserves original casing)
        first = group.iloc[0]

        unique_songs.append({
            "title": first["title"],
            "artist": first["artist"],
            "years": sorted(group["year"].unique().tolist()),
            "best_rank": int(group["rank"].min()),
            "appearances": len(group),
            "spotify_id": None,  # To be filled by Spotify matching script
        })

    # Sort by number of appearances (most charted first), then by best rank
    unique_songs.sort(key=lambda x: (-x["appearances"], x["best_rank"]))

    # Save unique songs
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_FILE, "w") as f:
        json.dump(unique_songs, f, indent=2)

    # Print analysis
    print("=" * 60)
    print("DEDUPLICATION ANALYSIS")
    print("=" * 60)
    print()
    print(f"Total chart entries: {len(raw_songs)}")
    print(f"Unique songs: {len(unique_songs)}")
    print(f"Duplicates removed: {len(raw_songs) - len(unique_songs)}")
    print()

    # Decade breakdown
    print("Songs by decade (first chart appearance):")
    decade_counts = defaultdict(int)
    for song in unique_songs:
        first_year = min(song["years"])
        decade = (first_year // 10) * 10
        decade_counts[decade] += 1

    for decade in sorted(decade_counts.keys()):
        print(f"  {decade}s: {decade_counts[decade]} songs")

    print()

    # Most appearances
    print("Songs with most year-end chart appearances:")
    for song in unique_songs[:10]:
        print(f"  {song['appearances']}x - \"{song['title']}\" by {song['artist']}")
        print(f"       Years: {song['years']}")

    print()

    # Artist analysis
    artist_counts = defaultdict(int)
    for song in unique_songs:
        artist_counts[normalize_string(song["artist"])] += 1

    top_artists = sorted(artist_counts.items(), key=lambda x: -x[1])[:15]
    print("Artists with most unique songs in dataset:")
    for artist, count in top_artists:
        print(f"  {count} songs - {artist}")

    print()
    print(f"Saved {len(unique_songs)} unique songs to: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
