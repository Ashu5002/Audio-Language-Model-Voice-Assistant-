"""
music_module.py - VLC-based Music Player (adapted from user's project)
"""
import os
import yt_dlp

try:
    import vlc
    VLC_AVAILABLE = True
except Exception:
    VLC_AVAILABLE = False

class MusicModule:
    def __init__(self):
        if VLC_AVAILABLE:
            self.vlc_instance  = vlc.Instance()
            self.music_player  = self.vlc_instance.media_player_new()
        else:
            self.vlc_instance  = None
            self.music_player  = None
        self._current_song = ""

    def refine_query(self, user_input: str) -> str:
        """Clean up user query for YouTube search."""
        stopwords = ["play", "song", "music", "please", "can you", "i want to listen", "put on"]
        query = user_input.lower()
        for w in stopwords:
            query = query.replace(w, "")
        return query.strip() or user_input

    def fetch_and_play(self, query: str) -> str:
        if not VLC_AVAILABLE:
            import webbrowser
            webbrowser.open(f"https://www.youtube.com/results?search_query={query.replace(' ','+')}")
            return f"🎵 Opening YouTube for '{query}' (install python-vlc for in-app playback)"

        try:
            ydl_opts = {
                'format': 'bestaudio/best',
                'noplaylist': True,
                'quiet': True,
                'no_warnings': True,
                'extract_flat': False,
            }
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                results = ydl.extract_info(f"ytsearch:{query}", download=False)
                if not results.get('entries'):
                    return "No results found."
                result    = results['entries'][0]
                title     = result['title']
                video_url = result['url']

                self.stop()
                media = self.vlc_instance.media_new(video_url)
                media.add_options(
                    ":http-user-agent=Mozilla/5.0",
                    ":network-caching=1500",
                    ":no-video"
                )
                self.music_player.set_media(media)
                self.music_player.play()
                self._current_song = title
                return f"🎵 Now playing: {title}"
        except Exception as e:
            return f"⚠️ Music error: {e}"

    def stop(self) -> str:
        if self.music_player and self.music_player.is_playing():
            self.music_player.stop()
            self._current_song = ""
            return "⏹ Music stopped"
        return "Nothing playing"

    def is_playing(self) -> bool:
        if self.music_player:
            return bool(self.music_player.is_playing())
        return False

    def current_song(self) -> str:
        return self._current_song

    def handle(self, user_input: str) -> str:
        cmd = user_input.lower().strip()
        if any(w in cmd for w in ["stop", "pause", "interrupt", "quiet"]):
            return self.stop()
        query = self.refine_query(user_input)
        return self.fetch_and_play(query)

# Singleton
_music = MusicModule()

def play_song(query: str) -> str:   return _music.fetch_and_play(query)
def stop_music() -> str:            return _music.stop()
def is_music_playing() -> bool:     return _music.is_playing()
def get_current_song() -> str:      return _music.current_song()
def handle_music(user_input: str) -> str: return _music.handle(user_input)