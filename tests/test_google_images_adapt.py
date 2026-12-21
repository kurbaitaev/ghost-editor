#!/usr/bin/env python3
"""Offline unit test for google_images.adapt(): the johnvc/google-images-api -> script field mapping.

    python tests/test_google_images_adapt.py      # no APIFY_TOKEN, no live Apify

Checks a realistic johnvc dataset sample (rows with link/domain, a notice row without imageUrl,
a row already in hooli naming passes through untouched) against what the rest of google_images.py
consumes: query, imageUrl, imageWidth, imageHeight, title stay; link -> contentUrl, domain -> origin.
"""
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
import google_images as G  # noqa: E402

SAMPLE = [
    # a normal johnvc row
    {"query": "colosseum rome", "title": "Colosseum by night", "imageUrl":
     "https://upload.wikimedia.org/x/colosseum.jpg?utm_source=apify", "imageWidth": 3840, "imageHeight": 2160,
     "link": "https://commons.wikimedia.org/wiki/File:Colosseum", "domain": "commons.wikimedia.org"},
    # a notice/error row with no imageUrl: must be dropped
    {"query": "colosseum rome", "notice": "few results"},
    # a row already in the old hooli naming: passes through unchanged
    {"query": "colosseum rome", "title": "old style", "imageUrl": "https://pics.example/a.jpg",
     "imageWidth": 1920, "imageHeight": 1080, "contentUrl": "https://pics.example/page", "origin": "pics.example"},
]

out = G.adapt(SAMPLE)
assert len(out) == 2, f"expected the notice row dropped, got {len(out)} rows"
a, b = out
assert a["contentUrl"] == "https://commons.wikimedia.org/wiki/File:Colosseum", a
assert a["origin"] == "commons.wikimedia.org", a
assert "link" not in a and "domain" not in a, "old keys must not linger"
assert a["imageUrl"].endswith(".jpg?utm_source=apify") and a["imageWidth"] == 3840 and a["title"] == "Colosseum by night"
assert b == SAMPLE[2], f"hooli-named row must pass through untouched, got {b}"

# inputs are not mutated (the caller may still want the raw dataset)
assert "link" in SAMPLE[0] and "domain" in SAMPLE[0]

# the fetch()/cmd_search() consumers read contentUrl and origin: prove the mapped row satisfies them
assert (a.get("contentUrl") or "") and a.get("origin")

print("test_google_images_adapt: OK (2 of 3 rows kept, link->contentUrl, domain->origin, hooli rows untouched)")
