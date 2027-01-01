# Peripheral Football

The code and chart data behind [peripheralfootball.com](http://www.peripheralfootball.com/), Tunde Rockson's football
analytics blog. The blog looks for things most fans have missed and tries to prove them with data.

Each post gets its own folder here, so you can check the numbers or rebuild the charts yourself.

## What's here

| Folder | What it holds |
| --- | --- |
| [`posts/`](posts) | One folder per post: the question, the script, the summary data and the charts. |
| [`shared/`](shared) | Code every post uses. `style.py` sets the look of the charts, `sources.py` downloads the data and `datawrapper.py` builds interactive charts. |
| [`archive/2021/`](archive/2021) | The original code from 2021, kept as it was. |

## Rebuild a chart

You need Python 3.12.

```
git clone https://github.com/TundeRockson/PeripheralFootball.git
cd PeripheralFootball
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python posts/<folder>/analysis.py
```

Replace `<folder>` with the post you want. On Windows, activate with `.venv\Scripts\activate`.

## Data

Raw data isn't stored here. The scripts download it from the original source into `.cache/`, which git ignores. Only the
small summary files behind each chart are committed. Every chart and every post's README names its source.

## The 2021 archive

- `Brentford.py` and `brentford.png`: what Brentford paid for ten players and what they sold them for.
- `PremierLeague.py`: combines Premier League match files and adds season, goals, shots and points columns.
- `PremierLeague`: an earlier, shorter version of the same script.

These won't run as they are. They point to folders on the computer they were written on, and the match files were never
part of this repository.
