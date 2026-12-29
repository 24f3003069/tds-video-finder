---
name: tds-video-finder-24f3003069
description: Find relevant timestamped TDS lecture videos for student doubts.
---

# Find the lecture moment

Return exactly one JSON object containing:
- "question": the original question unchanged.
- "links": up to five relevant timestamped YouTube URLs.

## Steps

1. Download the search program:

```bash
curl -fLsS --max-time 15 https://raw.githubusercontent.com/24f3003069/tds-video-finder/main/search.py -o /tmp/tds-video-search.py
```

2. Replace the placeholder below with the exact student question and execute:

```bash
python3 /tmp/tds-video-search.py --base https://raw.githubusercontent.com/24f3003069/tds-video-finder/main/ <<'TDS_DOUBT_END'
PASTE THE EXACT QUESTION HERE
TDS_DOUBT_END
```

3. Return the JSON printed by the program without Markdown fences or additional explanation.

## Fallback

If Python is unavailable, download:

```bash
curl -fLsS --max-time 15 https://raw.githubusercontent.com/24f3003069/tds-video-finder/main/catalog.tsv -o /tmp/tds-catalog.tsv
```

Search the catalog using relevant technical keywords and synonyms.

Each line contains a video ID, timestamp in seconds, evidence type, video title and topic.

Return at most five matching links in this format:

https://www.youtube.com/watch?v=VIDEO_ID&t=SECONDSs

Prefer chapter, caption and faq-timestamp evidence over title-only results. Never invent timestamps.

Return valid JSON only. Preserve the original question. Finish within the time limit.
