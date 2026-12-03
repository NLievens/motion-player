#!/usr/bin/env python3
"""
TODO Create Docstring
"""

# External Imports
import sys
import time
import json
import queue
import random
import pygame
import argparse
import threading
from pathlib import Path
from dataclasses import dataclass


import math
import wave
import struct

# ---------------------------------------------------------------------------
# Read Music Library & Define Tracks
# ---------------------------------------------------------------------------

@dataclass
class Track:
    # Defines the data stored for each individual track.

    title: str          # Song Title
    artist: str         # Artist Name
    length: float       # Song Duration [s]
    path: Path          # Filesystem Path To Audio File

    @property
    def label(self) -> str:
        # Define track.label
        return f"{self.artist} - {self.title}"


def load_library(json_path: Path) -> list[Track]:
    """Read the JSON written by music_library.py; skip entries whose file is gone."""

    # Read JSON File
    with open(json_path, encoding="utf-8") as f:
        data = json.load(f)

    tracks = []
    for path_str, info in data.items():
        # Retrieve Music Paths From JSON
        path = Path(path_str)

        # Skip File And Warn If Missing
        if not path.is_file():
            print(f"[warn] skipping missing file: {path}  (re-run the scan?)")
            continue

        # Append File To Tracklist
        tracks.append(Track(
            title=info.get("title") or path.stem,
            artist=info.get("artist") or "Unknown",
            length=float(info.get("length_seconds", 0)),
            path=path,
        ))
    
    return tracks


# ---------------------------------------------------------------------------
# Define Music Playing Modes (Order The Tracks In A Specific Way)
# ---------------------------------------------------------------------------

PLAY_MODES = {
    # Sort Alphabetically By Title First, Then By Artist
    "alph_title": lambda tracks: sorted(tracks, key=lambda t: (t.title.lower(), t.artist.lower())),

    # Sort Alphabetically By Artist First, Then By Title
    "alph_artist": lambda tracks: sorted(tracks, key=lambda t: (t.artist.lower(), t.title.lower())),

    # Use A Random Sort To Shuffle
    "shuffle": lambda tracks: random.sample(tracks, len(tracks)),
}


# ---------------------------------------------------------------------------
# Define Music Queue
# ---------------------------------------------------------------------------

class PlayQueue:
    """Holds the current ordering and a position in it. Knows nothing about audio."""

    def __init__(self, tracks: list[Track], mode: str = "shuffle"):
        self.library = tracks                       # Store Music Library
        self.mode = mode                            # Store Playback Mode
        self.order = PLAY_MODES[mode](tracks)       # Generate Playback Order From Mode
        self.index = 0                              # Start Playing At Start Of Order

    @property
    def current(self) -> Track:
        # Return Current Track Selected By Queue Index
        return self.order[self.index]

    def next(self) -> Track:
        # Advance To Next Song
        self.index += 1

        # Start New Round If List Completed
        if self.index >= len(self.order):
            self._start_new_round()
        
        return self.current

    def prev(self) -> Track:
        # Move One Position Back In Playlist
        if self.index > 0:
            self.index -= 1
        
        return self.current

    def set_mode(self, mode: str) -> None:
        """
        Changes the playback mode without interrupting the currently
        selected track.

        The current track is preserved, but the ordering of the
        remaining tracks is updated according to the new mode.
        """

        # Save Current Song
        playing = self.current

        # Update Mode And Create New Playlist Order
        self.mode = mode
        self.order = PLAY_MODES[mode](self.library)

        if mode == "shuffle":
            # Keep the current song at the front, shuffle everything after it.
            self.order.remove(playing)
            self.order.insert(0, playing)

            # Reset Index Since Current Song Is First
            self.index = 0

        else:
            # Update Index To Index Of Current Song In New Order
            self.index = self.order.index(playing)

    def _start_new_round(self) -> None:
        # Remember Last Song Played
        last = self.order[-1]

        # Create New Playback Order From Mode
        self.order = PLAY_MODES[self.mode](self.library)

        # Avoid playing the same song twice in a row across shuffle rounds.
        if len(self.order) > 1 and self.order[0] is last:
            # Select a random position other than the first
            swap = random.randrange(1, len(self.order))

            # Swap the first track with the randomly selected track
            self.order[0], self.order[swap] = self.order[swap], self.order[0]

        # Reset Index For New Round
        self.index = 0


# ---------------------------------------------------------------------------
# Define Music Player
# ---------------------------------------------------------------------------

class Player:
    """Thin wrapper around pygame.mixer so the backend can be swapped later."""

    def __init__(self):
        self._pg = pygame
        pygame.mixer.init()
        self.paused = False

    def play(self, track: Track) -> None:
        self._pg.mixer.music.load(str(track.path))
        self._pg.mixer.music.play()
        self.paused = False

    def toggle_pause(self) -> None:
        if self.paused:
            # Unpause When Toggled
            self._pg.mixer.music.unpause()
        else:
            # Pause When Toggled
            self._pg.mixer.music.pause()

        # Update State To Inverse
        self.paused = not self.paused

    def is_finished(self) -> bool:
        # get_busy() Returns True While Playing -> Combine With Paused!
        return not self.paused and not self._pg.mixer.music.get_busy()

    def position(self) -> float:
        # Retrieve Position In Track In [ms] (get_pos() returns -1 if playback has not started or the position cannot be determined)
        return max(0, self._pg.mixer.music.get_pos()) / 1000

    def stop(self) -> None:
        # Stop Music And Music Player
        self._pg.mixer.music.stop()
        self._pg.mixer.quit()






# # ------------------------------------------------------------------ Input ---

# def start_input_thread() -> "queue.Queue[str]":
#     """Read commands in the background so the main loop never blocks."""
    
#     # Create a thread-safe queue to store incoming commands.
#     commands: "queue.Queue[str]" = queue.Queue()

#     def reader():
#         for line in sys.stdin:
#             commands.put(line.strip().lower())
#         commands.put("q")  # stdin closed -> quit

#     threading.Thread(target=reader, daemon=True).start()
#     return commands











# # ---------------------------------------------------------------------------
# # Define Main
# # ---------------------------------------------------------------------------

# def fmt(seconds: float) -> str:
#     return f"{int(seconds // 60)}:{int(seconds % 60):02d}"


# HELP = "commands: [n]ext  [p]revious  [Enter/pause]  [m]ode toggle  [l]ist  [q]uit  (then Enter)"


# def main() -> None:
#     ap = argparse.ArgumentParser()
#     ap.add_argument("--json", type=Path, default=Path("library.json"), help="library file written by music_library.py (default: library.json)")
#     ap.add_argument("--mode", choices=PLAY_MODES, default="shuffle")
#     ap.add_argument("--demo", action="store_true", help="generate and play test tones")
#     args = ap.parse_args()

#     if args.demo:
#         args.json = make_demo_library(Path("demo_music"))
#         print("Generated demo library in demo_music/")
#     if not args.json.exists():
#         sys.exit(f"{args.json} not found. Run: python music_library.py scan <folder>")

#     tracks = load_library(args.json)
#     if not tracks:
#         sys.exit("No playable tracks found.")

#     play_queue = PlayQueue(tracks, args.mode)
#     player = Player()
#     commands = start_input_thread()

#     def announce():
#         t = play_queue.current
#         print(f"[{play_queue.mode}] Now playing: {t.label} ({fmt(t.length)})")

#     print(HELP)
#     player.play(play_queue.current)
#     print()
#     announce()

#     try:
#         while True:
#             # 1) handle any typed commands
#             while not commands.empty():
#                 cmd = commands.get()
#                 if cmd in ("q", "quit"):
#                     return
#                 elif cmd in ("n", "next"):
#                     player.play(play_queue.next())
#                     announce()
#                 elif cmd in ("p", "prev", "previous"):
#                     player.play(play_queue.prev())
#                     announce()
#                 elif cmd in ("", "pause", "space"):
#                     player.toggle_pause()
#                     print("paused" if player.paused else "resumed")
#                 elif cmd in ("m", "mode"):
#                     new_mode = "shuffle" if play_queue.mode == "alphabetical" else "alphabetical"
#                     play_queue.set_mode(new_mode)
#                     print(f"mode -> {new_mode}")
#                 elif cmd in ("l", "list"):
#                     for i, t in enumerate(play_queue.order):
#                         marker = ">" if i == play_queue.index else " "
#                         print(f" {marker} {i + 1:>3}. {t.label}")
#                 else:
#                     print(HELP)

#             # 2) advance when the current song ends
#             if player.is_finished():
#                 player.play(play_queue.next())
#                 announce()

#             time.sleep(0.2)
#     except KeyboardInterrupt:
#         pass
#     finally:
#         player.stop()
#         print("\nbye")


# if __name__ == "__main__":
#     main()
