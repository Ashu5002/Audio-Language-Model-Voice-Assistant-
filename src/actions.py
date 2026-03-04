"""
actions.py - The Action Engine with Background Music Player
"""

import webbrowser
import subprocess
import threading
import time
import platform
import os
import re
import shutil
from typing import Optional

# ── Pygame for background music ───────────────────────────────────────────────
try:
    import pygame
    pygame.mixer.init()
    PYGAME_AVAILABLE = True
except Exception:
    PYGAME_AVAILABLE = False

# ── yt-dlp for downloading audio ─────────────────────────────────────────────
try:
    import yt_dlp
    YTDLP_AVAILABLE = True
except Exception:
    YTDLP_AVAILABLE = False

_music_playing = False
_current_song  = ""

def _find_ffmpeg():
    """Find ffmpeg path on Windows."""
    # Check PATH first
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg:
        return ffmpeg
    # Common Windows install paths
    common_paths = [
        r"C:\ffmpeg\bin\ffmpeg.exe",
        r"C:\Program Files\ffmpeg\bin\ffmpeg.exe",
        os.path.expanduser(r"~\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-8.0.1-full_build\bin\ffmpeg.exe"),
    ]
    for p in common_paths:
        if os.path.exists(p):
            return p
    return None

def play_music_background(query: str = "lofi hip hop") -> str:
    """Download and play music in background using yt-dlp + pygame."""
    global _music_playing, _current_song

    if not YTDLP_AVAILABLE:
        url = f"https://www.youtube.com/results?search_query={query.replace(' ', '+')}"
        webbrowser.open(url)
        return f"🎵 Opening YouTube → '{query}'"

    def _download_and_play(q):
        global _music_playing, _current_song
        try:
            tmp_dir  = os.path.dirname(os.path.abspath(__file__))
            tmp_path = os.path.join(tmp_dir, "temp_music.mp3")

            # Stop pygame and release file before removing
            if PYGAME_AVAILABLE:
                pygame.mixer.music.stop()
                pygame.mixer.music.unload()
            time.sleep(0.3)
            if os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except Exception:
                    pass

            ffmpeg_path = _find_ffmpeg()

            ydl_opts = {
                'format': 'bestaudio/best',
                'outtmpl': os.path.join(tmp_dir, 'temp_music'),
                'postprocessors': [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '128',
                }],
                'quiet': True,
                'no_warnings': True,
                'default_search': 'ytsearch1',
                'noplaylist': True,
            }

            if ffmpeg_path:
                ydl_opts['ffmpeg_location'] = os.path.dirname(ffmpeg_path)

            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([q])

            if PYGAME_AVAILABLE and os.path.exists(tmp_path):
                pygame.mixer.music.load(tmp_path)
                pygame.mixer.music.play()
                _music_playing = True
                _current_song  = q
                print(f"[Music] Now playing: {q}")
        except Exception as e:
            print(f"[Music] Error: {e}")
            _music_playing = False

    thread = threading.Thread(target=_download_and_play, args=(query,), daemon=True)
    thread.start()
    return f"🎵 Loading: '{query}' — will play in ~10 seconds..."


def stop_music() -> str:
    global _music_playing, _current_song
    try:
        if PYGAME_AVAILABLE:
            pygame.mixer.music.stop()
        _music_playing = False
        _current_song  = ""
        return "⏹️ Music stopped"
    except Exception as e:
        return f"⏹️ Stop attempted: {e}"


def is_music_playing() -> bool:
    if PYGAME_AVAILABLE:
        return pygame.mixer.music.get_busy()
    return _music_playing


def get_current_song() -> str:
    return _current_song


# ── Intent Detection ──────────────────────────────────────────────────────────

def detect_intent(response_text: str) -> Optional[str]:
    cmd = response_text.lower()
    if any(k in cmd for k in ["play music", "play song", "play some", "playing music", "[play music]", "playing song"]):
        return "play_music"
    if any(k in cmd for k in ["open calculator", "launch calculator"]):
        return "open_calculator"
    if "search google for" in cmd or "google search" in cmd:
        return "search_google"
    if any(k in cmd for k in ["set a timer", "start a timer", "timer for"]):
        return "set_timer"
    if any(k in cmd for k in ["emergency", "fire alarm", "call for help"]):
        return "emergency_alert"
    return None


def execute_action(response_text: str) -> Optional[str]:
    intent = detect_intent(response_text)
    if intent is None:
        return None
    if intent == "play_music":    return _play_music(response_text)
    if intent == "open_calculator": return _open_calculator()
    if intent == "search_google": return _search_google(response_text)
    if intent == "set_timer":     return _set_timer(response_text)
    if intent == "emergency_alert": return _emergency_alert()
    return None


def _play_music(response_text: str) -> str:
    query = "lofi hip hop"
    for kw in ["play ", "song ", "music "]:
        if kw in response_text.lower():
            idx   = response_text.lower().index(kw) + len(kw)
            chunk = response_text[idx:idx+50].split(".")[0].split(",")[0].strip()
            if chunk and len(chunk) > 2:
                query = chunk
                break
    return play_music_background(query)


def _open_calculator() -> str:
    try:
        if platform.system() == "Windows":
            subprocess.Popen("calc.exe")
        elif platform.system() == "Darwin":
            subprocess.Popen(["open", "-a", "Calculator"])
        return "🖩 Action: Calculator opened"
    except Exception as e:
        return f"⚠️ Could not open calculator: {e}"


def _search_google(response_text: str) -> str:
    query = "latest news"
    marker = "search google for"
    if marker in response_text.lower():
        idx   = response_text.lower().index(marker) + len(marker)
        query = response_text[idx:idx+60].split(".")[0].strip()
    url = f"https://www.google.com/search?q={query.replace(' ', '+')}"
    webbrowser.open(url)
    return f"🔍 Action: Googling → '{query}'"


def _set_timer(response_text: str) -> str:
    minutes = 1
    match = re.search(r"(\d+)\s*(minute|min|second|sec)", response_text.lower())
    if match:
        value   = int(match.group(1))
        unit    = match.group(2)
        minutes = value if "min" in unit else max(1, value // 60)
    threading.Thread(
        target=lambda m: (time.sleep(m * 60), print(f"\n⏰ Timer done! ({m} min)")),
        args=(minutes,), daemon=True
    ).start()
    return f"⏱️ Action: Timer set for {minutes} minute(s)"


def _emergency_alert() -> str:
    return "🚨 EMERGENCY DETECTED 🚨\nCall: 911 (US) / 999 (UK) / 112 (EU)\nStay calm!"