from ytmusicapi import YTMusic
from typing import List, Dict, Optional

import json
import os

class YTMClient:
    def __init__(self):
        if os.path.exists("headers_auth.json"):
            print("Login found! Using authenticated client.")
            try:
                with open("headers_auth.json", "r") as f:
                    headers = json.load(f)
                self.yt = YTMusic(auth=json.dumps(headers)) # Pass as JSON string or dict? Usually file path or raw headers string.
                # Actually, if passed as string it might trigger the check again unless it looks like raw headers.
                # Let's try passing the dict if supported, or constructing it differently. 
                # Re-reading docs: auth can be json filename. 
                # If I pass the dict directly? self.yt = YTMusic(auth=headers)?
                # Let's try passing the dict.
                self.yt = YTMusic(auth=json.dumps(headers)) 
            except Exception as e:
                print(f"Auth failed: {e}. Falling back to guest.")
                self.yt = YTMusic()
        else:
            print("No login found. Using guest client.")
            self.yt = YTMusic()

    def search(self, query: str, filter: str = None) -> List[Dict]:
        """
        Search for songs, albums, artists.
        filter options: songs, videos, albums, artists, playlists, community_playlists, featured_playlists, uploads
        """
        try:
            results = self.yt.search(query, filter=filter)
            return results
        except Exception as e:
            print(f"Error searching: {e}")
            return []

    def get_artist(self, channelId: str) -> Dict:
        try:
            return self.yt.get_artist(channelId)
        except Exception as e:
            print(f"Error getting artist: {e}")
            return {}

    def get_album(self, browseId: str) -> Dict:
        try:
            return self.yt.get_album(browseId)
        except Exception as e:
            print(f"Error getting album: {e}")
            return {}
            
    def get_song(self, videoId: str) -> Dict:
         try:
            return self.yt.get_song(videoId)
         except Exception as e:
            print(f"Error getting song: {e}")
            return {}
