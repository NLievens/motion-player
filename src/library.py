"""
Scan a music folder, extract audio metadata, and store it in a JSON library.

Existing metadata is reused when files have not changed, while new or
modified files are scanned and the library is updated accordingly.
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
    """Extract track metadata from an audio file.

    Reads the title, artist, and duration from the file's metadata, falling
    back to the filename when metadata is missing.

    Args:
        path (Path): Path to the audio file.

    Returns:
        dict: Track metadata containing the title, artist, duration in
            seconds and formatted as MM:SS, and file modification time.
    """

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
    """Scan a music folder and update its JSON library.

    Recursively scans for supported audio files, reuses cached metadata
    for unchanged files, and extracts metadata for new or modified files.
    Files that no longer exist are removed from the updated library.

    Args:
        FOLDER (Path): Root directory of the music collection.

    Returns:
        None: Saves the updated library to 'library.json' in the
            specified folder.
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

