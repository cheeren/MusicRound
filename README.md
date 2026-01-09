# MusicRound

A trivia training app to help your team master song identification.

## Setup

### 1. Create virtual environment

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Add Spotify credentials

Copy `.env.example` to `.env` and fill in your Spotify API credentials:

```bash
cp .env.example .env
# Edit .env with your credentials
```

Get credentials from: https://developer.spotify.com/dashboard

### 3. Run the data pipeline

```bash
# Step 1: Fetch Billboard year-end charts (1958-2024)
python scripts/fetch_billboard.py

# Step 2: Deduplicate and analyze
python scripts/deduplicate.py

# Step 3: Match to Spotify (requires .env credentials)
python scripts/match_spotify.py
```

## Project Structure

```
MR/
├── scripts/
│   ├── fetch_billboard.py    # Fetch year-end Hot 100 charts
│   ├── deduplicate.py        # Remove duplicates, analyze data
│   └── match_spotify.py      # Match songs to Spotify track IDs
├── data/
│   ├── billboard_raw.json    # Raw chart data
│   ├── songs_unique.json     # Deduplicated songs
│   └── songs_with_spotify.json  # Final dataset with Spotify IDs
├── requirements.txt
├── .env.example
└── TODO.md                   # Future features roadmap
```
