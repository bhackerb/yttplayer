from textual.app import App, ComposeResult
from textual.widgets import Header, Footer, Input, Static, ListView, ListItem, Label
from textual.containers import Container
from textual.binding import Binding
from backend import YTMClient
from player import Player
import asyncio

class ResultItem(ListItem):
    def __init__(self, label: str, data: dict):
        self.label_text = label
        super().__init__(Label(label))
        self.data = data

class YTTPlayerApp(App):
    CSS = """
    Screen { layout: vertical; }
    Input { dock: top; }
    ListView { height: 1fr; border: solid green; }
    #player_controls { dock: bottom; height: 3; border: solid blue; content-align: center middle; }
    """
    
    BINDINGS = [
        ("d", "toggle_dark", "Toggle dark mode"), 
        ("q", "quit", "Quit"),
        ("/", "focus_search", "Search"),
        Binding("escape", "go_back", "Back"),
        ("space", "toggle_pause", "Play/Pause"),
        ("m", "toggle_mute", "Mute"),
    ]

    def __init__(self):
        super().__init__()
        self.client = YTMClient()
        self.player = Player()
        self.navigation_stack = [] # Stack of list items to restore

    def compose(self) -> ComposeResult:
        yield Header()
        yield Input(placeholder="Search for songs, artists, albums...", id="search_box")
        yield ListView(id="results_list")
        yield Static("Player Stopped", id="player_controls")
        yield Footer()

    def on_mount(self):
        self.query_one("#search_box").focus()
        self.set_interval(1.0, self.check_playback)

    def check_playback(self):
        # Check if player finished a song
        if self.player.is_playing and self.player.is_idle():
            # Player thinks it's playing but mpv is idle -> song finished
            next_track = self.player.play_next()
            if next_track:
                self._update_player_status(f"Playing: {next_track.get('title', 'Unknown')}")
            else:
                self.player.stop()
                self._update_player_status("Stopped")

    def action_focus_search(self):
        self.query_one("#search_box").focus()

    def action_go_back(self):
        if not self.navigation_stack:
            return
        
        # Pop previous state
        previous_items = self.navigation_stack.pop()
        list_view = self.query_one("#results_list")
        list_view.clear()
        for item in previous_items:
            # Recreate items properly from snapshot data
            # Snapshot contains dictionaries {'label': str, 'data': dict}
            if isinstance(item, dict):
                 list_view.append(ResultItem(item['label'], item['data']))
            elif isinstance(item, ResultItem):
                list_view.append(item)
            
    def action_toggle_pause(self):
        self.player.pause()
        self._update_player_status()

    def action_toggle_mute(self):
        # TODO: Implement proper mute in Player class or toggle volume
        pass

    def _update_player_status(self, text=None):
        if text:
            status = text
        else:
            status = f"Playing: {self.player.current_title}" if self.player.is_playing else "Paused/Stopped"
        self.query_one("#player_controls").update(status)

    async def on_input_submitted(self, message: Input.Submitted):
        query = message.value
        if not query: return
            
        list_view = self.query_one("#results_list")
        
        # Clear stack on new search
        self.navigation_stack = []
        list_view.clear()
        self.player.clear_queue() # Clear queue on new search? Maybe.
        
        results = await asyncio.to_thread(self.client.search, query)
        
        for result in results:
            result_type = result.get('resultType', 'unknown')
            title = result.get('title') or result.get('artist') or "Unknown Title"
            
            label_text = f"[{result_type.upper()}] {title}"
            if 'artists' in result and result['artists']:
                artist_name = result['artists'][0]['name']
                label_text += f" - {artist_name}"
            
            list_view.append(ResultItem(label_text, result))

    async def on_list_view_selected(self, message: ListView.Selected):
        item = message.item
        if not isinstance(item, ResultItem):
            return

        data = item.data
        result_type = data.get('resultType')
        
        list_view = self.query_one("#results_list")

        if result_type in ['song', 'video']:
            video_id = data['videoId']
            url = f"https://music.youtube.com/watch?v={video_id}"
            title = data.get('title', 'Unknown')
            
            self.player.play(url, title)
            self._update_player_status(f"Playing: {title}")
            
            # Queue logic: If we are in a list of songs (likely an album or playlist view), 
            # queue the subsequent items.
            # We can check if siblings are songs.
            queue = []
            start_queue = False
            for child in list_view.children:
                if child == item:
                    start_queue = True
                    continue # Skip current
                if start_queue and isinstance(child, ResultItem):
                    c_data = child.data
                    if c_data.get('resultType') in ['song', 'video']:
                        q_url = f"https://music.youtube.com/watch?v={c_data['videoId']}"
                        queue.append({'url': q_url, 'title': c_data.get('title', 'Unknown')})
            
            if queue:
                self.player.set_queue(queue)
                self.notify(f"Queued {len(queue)} tracks")
            
        elif result_type == 'album':
            browse_id = data['browseId']
            # Save current list to stack
            self._push_stack(list_view)
            list_view.clear()
            
            album_data = await asyncio.to_thread(self.client.get_album, browse_id)
            tracks = album_data.get('tracks', [])
            
            for track in tracks:
                track['resultType'] = 'song' # Normalize type for playback
                # Ensure track has artists info if missing (inherits from album)
                if 'artists' not in track:
                    artists = data.get('artists')
                    track['artists'] = [{'name': artists[0]['name']}] if (artists and len(artists) > 0) else []
                
                list_view.append(ResultItem(f"{track['title']}", track))

        elif result_type == 'artist':
            browse_id = data['browseId']
            self._push_stack(list_view)
            list_view.clear()
            
            artist_data = await asyncio.to_thread(self.client.get_artist, browse_id)
            
            # Show albums (and maybe singles?)
            # The structure of artist_data varies, usually has 'albums' key with 'results'
            if 'albums' in artist_data and 'results' in artist_data['albums']:
                for album in artist_data['albums']['results']:
                    album['resultType'] = 'album'
                    list_view.append(ResultItem(f"[ALBUM] {album['title']}", album))
            
            # Show songs (top songs)
            if 'songs' in artist_data and 'results' in artist_data['songs']:
                 for song in artist_data['songs']['results']:
                    song['resultType'] = 'song'
                    list_view.append(ResultItem(f"[SONG] {song['title']}", song))

    def _push_stack(self, list_view):
        # Create a copy of items to restore later. 
        # Store as dicts to avoid pickling/widget issues
        snapshot = []
        for item in list_view.children:
            if isinstance(item, ResultItem):
                snapshot.append({'label': item.label_text, 'data': item.data})
        
        self.navigation_stack.append(snapshot)

if __name__ == "__main__":
    app = YTTPlayerApp()
    app.run()
