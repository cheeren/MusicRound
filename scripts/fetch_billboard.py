"""
Fetch Billboard Hot 100 data from pre-built dataset.
Source: https://github.com/mhollingshead/billboard-hot-100

Since billboard.py is currently broken (Billboard changed their website),
we use this community-maintained dataset of all weekly charts since 1958.

We process weekly data to create year-end-style rankings based on
chart performance (weeks on chart, peak position).

Outputs raw data to data/billboard_raw.json
"""

import json
from pathlib import Path
from collections import defaultdict
import urllib.request

# Data source - community maintained Billboard Hot 100 dataset
# Contains every weekly chart from August 4, 1958 to present
DATA_URL = "https://raw.githubusercontent.com/mhollingshead/billboard-hot-100/main/all.json"

OUTPUT_FILE = Path(__file__).parent.parent / "data" / "billboard_raw.json"

# Years to include (Hot 100 started in 1958)
START_YEAR = 1958
END_YEAR = 2024


def calculate_song_score(weeks_on_chart: int, peak_position: int) -> float:
    """
    Calculate a score for ranking songs within a year.
    Higher score = better performing song.

    Formula rewards:
    - More weeks on chart
    - Higher peak position (lower number = better)
    """
    # Invert peak position so #1 gets highest score
    peak_score = 101 - peak_position
    return (weeks_on_chart * 2) + peak_score


def main():
    print("Fetching Billboard Hot 100 data...")
    print(f"Source: {DATA_URL}")
    print()

    # Download the dataset
    print("Downloading (this may take a minute, it's ~50MB)...")
    with urllib.request.urlopen(DATA_URL) as response:
        all_charts = json.loads(response.read().decode())

    print(f"Downloaded {len(all_charts)} weekly charts")
    print()

    # Process weekly charts into per-year song performance
    # Key: (year, title_lower, artist_lower) -> song data
    yearly_songs = defaultdict(lambda: {
        "title": None,
        "artist": None,
        "year": None,
        "weeks_on_chart": 0,
        "peak_position": 101,
        "appearances": [],  # list of (date, position)
    })

    print("Processing charts...")
    for chart in all_charts:
        date = chart["date"]
        year = int(date[:4])

        if year < START_YEAR or year > END_YEAR:
            continue

        for entry in chart["data"]:
            title = entry["song"]
            artist = entry["artist"]
            position = entry["this_week"]
            peak = entry.get("peak_position", position)
            weeks = entry.get("weeks_on_chart", 1)

            # Create key for deduplication within year
            key = (year, title.lower().strip(), artist.lower().strip())

            song = yearly_songs[key]
            if song["title"] is None:
                song["title"] = title
                song["artist"] = artist
                song["year"] = year

            song["weeks_on_chart"] = max(song["weeks_on_chart"], weeks)
            song["peak_position"] = min(song["peak_position"], peak)
            song["appearances"].append((date, position))

    print(f"Found {len(yearly_songs)} song-year combinations")
    print()

    # Convert to list and calculate scores
    songs_list = []
    for key, song in yearly_songs.items():
        song["score"] = calculate_song_score(
            song["weeks_on_chart"],
            song["peak_position"]
        )
        # Remove appearances list to save space (we just needed it for counting)
        del song["appearances"]
        songs_list.append(song)

    # Group by year and take top 200 per year (like year-end charts)
    by_year = defaultdict(list)
    for song in songs_list:
        by_year[song["year"]].append(song)

    # Sort each year by score and take top 200
    final_songs = []
    for year in sorted(by_year.keys()):
        year_songs = sorted(by_year[year], key=lambda x: -x["score"])[:200]
        for rank, song in enumerate(year_songs, 1):
            final_songs.append({
                "rank": rank,
                "title": song["title"],
                "artist": song["artist"],
                "year": year,
                "weeks_on_chart": song["weeks_on_chart"],
                "peak_position": song["peak_position"],
            })

    # Save
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_FILE, "w") as f:
        json.dump(final_songs, f, indent=2)

    # Summary
    years_covered = END_YEAR - START_YEAR + 1
    print("=" * 60)
    print("BILLBOARD DATA SUMMARY")
    print("=" * 60)
    print(f"Years covered: {START_YEAR}-{END_YEAR} ({years_covered} years)")
    print(f"Songs per year: up to 200 (top performers)")
    print(f"Total entries: {len(final_songs)}")
    print()
    print(f"Saved to: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
