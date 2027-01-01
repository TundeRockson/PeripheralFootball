"""Build interactive charts in Datawrapper, which Substack can embed.

The token comes from the DATAWRAPPER_TOKEN environment variable. It needs chart:read and chart:write.
"""

import json
import os
from pathlib import Path

import requests

API = "https://api.datawrapper.de/v3/charts"


def call(method, path="", **kwargs):
    headers = {"Authorization": f"Bearer {os.environ.get('DATAWRAPPER_TOKEN', 'set-by-proxy')}", **kwargs.pop("headers", {})}
    response = requests.request(method, API + path, headers=headers, timeout=60, **kwargs)
    response.raise_for_status()
    return response


def publish(ids_file, name, kind, title, intro, notes, data, visualize, axes=None, height=None):
    """Create the chart the first time and update the same one after that, so its link never changes."""
    ids_file = Path(ids_file)
    ids = json.loads(ids_file.read_text()) if ids_file.exists() else {}
    if name not in ids:
        ids[name] = call("POST", json={"type": kind, "title": title}).json()["id"]
        ids_file.write_text(json.dumps(ids, indent=2) + "\n")
    chart = ids[name]
    call("PUT", f"/{chart}/data", data=data.to_csv(index=False).encode(), headers={"Content-Type": "text/csv"})
    metadata = {
        "describe": {"intro": intro, "source-name": "FPL via fpl-pipeline",
                     "source-url": "https://github.com/TundeRockson/fpl-pipeline", "byline": "Peripheral Football"},
        "annotate": {"notes": notes},
        "axes": axes or {},
        "visualize": visualize,
    }
    call("PATCH", f"/{chart}", json={"type": kind, "title": title, "language": "en-GB", "metadata": metadata})
    call("POST", f"/{chart}/publish")
    return chart


def png(chart, path, width=600):
    """Save a picture of the chart, to check how it looks."""
    query = {"width": width, "height": "auto", "plain": "false", "zoom": 2, "unit": "px"}
    Path(path).write_bytes(call("GET", f"/{chart}/export/png", params=query).content)
