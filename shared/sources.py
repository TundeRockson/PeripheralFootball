"""One loader per data source. Raw files land in .cache/, which git ignores."""

from pathlib import Path

import pandas as pd
import requests

CACHE = Path(__file__).resolve().parents[1] / ".cache"


def fetch(url, name, refresh=False):
    """Download a file once and return its path. refresh=True downloads it again."""
    path = CACHE / name
    if refresh or not path.exists():
        response = requests.get(url, timeout=60)
        response.raise_for_status()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(response.content)
    return path


def football_data(season, league="E0", refresh=False):
    """Match results and team stats from football-data.co.uk.

    season is the start year, so 2025 means 2025-26. E0 is the Premier League.
    Use refresh=True for a season still being played.
    """
    code = f"{season % 100:02d}{(season + 1) % 100:02d}"
    url = f"https://www.football-data.co.uk/mmz4281/{code}/{league}.csv"
    path = fetch(url, f"football-data/{code}-{league}.csv", refresh)
    return pd.read_csv(path, encoding="utf-8-sig")


def player_gameweeks(tag="data-2026-12-31", refresh=False):
    """Every Premier League player and gameweek, from fpl-pipeline's published release.

    The tag pins one release, so a chart can be rebuilt later. Match players on player_code.
    xG is missing before gameweek 16 of 2022-23 but reads 0, so use 2023-24 onward.
    """
    url = f"https://github.com/TundeRockson/fpl-pipeline/releases/download/{tag}/player_gameweeks.parquet"
    return pd.read_parquet(fetch(url, f"fpl-pipeline/{tag}/player_gameweeks.parquet", refresh))


def vaastav(season, file, refresh=False):
    """A season file from the vaastav archive, such as gws/merged_gw.csv. Pinned to the commit fpl-pipeline uses."""
    commit = "7ca01d3821a68ced454cd1f2195be40ed697629b"
    url = f"https://raw.githubusercontent.com/vaastav/Fantasy-Premier-League/{commit}/data/{season}/{file}"
    # the merged file repeats a few rows exactly
    return pd.read_csv(fetch(url, f"vaastav/{season}/{file}", refresh), low_memory=False).drop_duplicates()
