"""
TODO Create Docstring
"""

# External Imports
import json
from pathlib import Path
from mutagen import File as MutagenFile

# Define Supported Audio Formats
EXTENSIONS = {".mp3", ".flac", ".m4a", ".ogg", ".wav", ".opus"}


# ---------------------------------------------------------------------------
# Define Music Reading And Storage Functions
# ---------------------------------------------------------------------------

def read_track(path: Path) -> dict:
    """Read title, artist and duration from an audio file."""

    # Retrieve Audiofile From Path
    audio = MutagenFile(path, easy=True)

    # Initialise Variables
    title = artist = None
    length = 0.0

    # Retrieve Info From Metadata
    if audio is not None:
        length = audio.info.length
        title = (audio.get("title") or [None])[0]
        artist = (audio.get("artist") or [None])[0]

    # Fallback for files without metadata
    if not title or not artist:
        stem = path.stem.replace("_-_", " - ").replace("_", " ")

        if " - " in stem:
            guess_title, guess_artist = stem.split(" - ", 1)
            title = title or guess_title.strip()
            artist = artist or guess_artist.strip()

    return {
        "title": title or path.stem,
        "artist": artist or "Unknown",
        "length_seconds": round(length, 1),
        "length": f"{int(length // 60)}:{int(length % 60):02d}",
        "mtime": path.stat().st_mtime,
    }

def update_library(FOLDER):
    """
    TODO Create Docstring
    """

    # Define File Path From Folder Name
    LIBRARY_FILE = FOLDER / "library.json"

    # Load existing library, or create an empty one
    if LIBRARY_FILE.exists():
        library = json.loads(LIBRARY_FILE.read_text(encoding="utf-8"))
        
    else:
        library = {}

    # Keep track of files that still exist in the music folder
    updated_library = {}

    # Scan all supported music files
    for path in sorted(FOLDER.rglob("*")):

        # Skip Unsupported Files
        if path.suffix.lower() not in EXTENSIONS:
            continue

        key = str(path)
        mtime = path.stat().st_mtime

        # Reuse existing metadata if the file has not changed
        if key in library and library[key]["mtime"] == mtime:
            updated_library[key] = library[key]

        # Otherwise, read the metadata again
        else:
            try:
                updated_library[key] = read_track(path)
                print(f"Read: {path.name}")

            except Exception as e:
                print(f"Skipped {path.name}: {e}")

    # Save the updated library
    LIBRARY_FILE.write_text(json.dumps(updated_library, indent=2, ensure_ascii=False), encoding="utf-8")

    # Print Completion Statement
    print(f"\n{len(updated_library)} Tracks Stored In {LIBRARY_FILE} ({len(updated_library) - len(library)} Updates)\n")

