# TDS Video Finder

An individual retrieval system for the Tools in Data Science lecture-moment assignment. It uses a partitioned, field-weighted lexical search index served from this repository, with no paid API or runtime server requirement.

## How it works

- Official TDS course source: https://github.com/sanand0/tools-in-data-science-public (MIT license for the course repository).
- Videos are discovered from official course-page links, its archived live-session list, and the official linked channel/playlists.
- Public YouTube chapter metadata supplies exact chapter-start times. Where explicitly timestamped, course FAQ-style transcriptions supply additional anchors. Course topic headings and transcript-derived keywords improve retrieval.
- Title-only entries are lower-confidence candidates at the beginning of a topic video, not verified transcript timestamps.
- search.py reads a doubt, fetches only selected posting/document shards from the raw GitHub data host, ranks them, and returns up to five links as JSON. No credentials are required.

**Coverage limitation:** YouTube did not return caption text for the initial test and later rate-limited metadata fetches. The initial build has 493 course-linked video IDs, 1,968 published chapter records, 37 explicit FAQ timestamp records and 370 title-only records. It is not a full timed transcript corpus. Some course links may have been unavailable or not yet indexed, and title-only moments are not transcript-verified. The hidden grading doubts have not been tested. Review and supplement the corpus with legitimately available caption files for better recall.

## Test locally after extracting the ZIP

From this directory, using Python 3:

    python search.py --base index --explain "Where do they discuss GitHub Actions and Docker?"

Diagnostic evidence appears on stderr; stdout contains exactly the required answer JSON. The --base index test uses the provided local files; omit it after publishing to exercise the HTTPS data host.

## Skill submission URL (after all files are uploaded)

https://raw.githubusercontent.com/24f3003069/tds-video-finder/main/SKILL.md

Open that URL in an incognito window and confirm that it returns the plain text of the skill. The repository also needs every file under index/ and search.py. The assignment checks that the GET works; press **Save** on the assignment after verifying.

## Maintain data

The optional GitHub Actions workflow refreshes the data once a day and can be started manually. It is conservative: it preserves cached metadata, fetches only a limited batch of missing/new videos, stops if an entire batch fails, and rebuilds the static index. YouTube can rate-limit or block cloud runners, so check the workflow output periodically; do not try to bypass access restrictions.

Manual refresh:

    python refresh.py --cache .metadata-tmp --workers 2 --limit 25
    python build_index.py --cache .metadata-tmp --out index

If you have authorized downloaded caption tracks, import them as derived keywords and timing anchors before rebuilding the index:

    python import_captions.py --captions-dir captions --cache .metadata-tmp
    python build_index.py --cache .metadata-tmp --out index

Run refresh once first to prepare the manifest/cache. Do not upload unlicensed raw captions or credentials. The importer supports YouTube JSON3 subtitles and WebVTT/SRT timing tracks, and retains compact derived segments rather than complete transcripts.

The course repository license and attribution are included in LICENSE-source.txt. Keep the submission unique to your own repository. Review the instructions, test with real course doubts, and maintain the data before grading. Do not edit the skill after the deadline.
