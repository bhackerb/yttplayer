import subprocess
import os
import json
import socket
import time
import logging

logger = logging.getLogger("Player")

class Player:
    def __init__(self):
        self.ipc_path = f"/tmp/mpv_socket_{os.getpid()}"
        self.process = None
        self.queue = []
        self.current_title = None
        self._is_playing_state = False # User intent (paused/playing)

    def _start_mpv(self):
        if self.process:
            return True

        # Start mpv in idle mode with IPC
        cmd = [
            "mpv",
            "--idle",
            f"--input-ipc-server={self.ipc_path}",
            "--no-video",
            "--no-terminal", # Keep it quiet in TUI
            "--log-file=mpv_debug.log"
        ]
        
        try:
            self.process = subprocess.Popen(cmd)
            # Wait for socket to appear
            retries = 20
            while not os.path.exists(self.ipc_path) and retries > 0:
                time.sleep(0.1)
                retries -= 1
            
            if retries == 0:
                logger.error("MPV socket failed to appear")
                return False
            return True
        except Exception as e:
            logger.error(f"Failed to start mpv: {e}")
            return False

    def play(self, url: str, title: str = None):
        if not self.process:
            if not self._start_mpv():
                return
        
        self.current_title = title
        self._is_playing_state = True
        
        # Load and play
        self._send_command({"command": ["loadfile", url]})
        self._send_command({"command": ["set_property", "pause", False]})

    def _send_command(self, command: dict):
        if not os.path.exists(self.ipc_path):
            return None
            
        try:
            client = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            client.connect(self.ipc_path)
            message = json.dumps(command) + "\n"
            client.send(message.encode('utf-8'))
            
            # Read response if available
            response_data = b""
            # Simple read with timeout? Or just read until newline.
            client.settimeout(0.1)
            try:
                while True:
                    chunk = client.recv(4096)
                    if not chunk: break
                    response_data += chunk
                    if b'\n' in chunk: break
            except socket.timeout:
                pass
            client.close()
            
            if response_data:
                # There might be multiple lines (events), we want the one for our command request_id?
                # For simplicity, we just parse the first or last valid JSON.
                # Usually mpv response to command is immediate.
                # Let's try to find a line with "data" or "error".
                for line in response_data.decode('utf-8').split('\n'):
                    if not line: continue
                    try:
                        return json.loads(line)
                    except: pass
            return None
        except Exception as e:
            logger.error(f"IPC Error: {e}")
            return None

    def set_queue(self, tracks: list):
        """Sets the play queue (list of dicts with 'url' and 'title')."""
        self.queue = tracks
        print(f"Queue set with {len(tracks)} tracks")
        
    def add_to_queue(self, track: dict):
        self.queue.append(track)
        
    def clear_queue(self):
        self.queue = []

    def play_next(self):
        if not self.queue:
            self._is_playing_state = False
            self.current_title = None
            return None
            
        track = self.queue.pop(0)
        self.play(track['url'], track.get('title'))
        return track

    def is_idle(self) -> bool:
        """Checks if mpv is idle (finished playing)."""
        if not self.process:
            return True
            
        try:
            # query idle-active. If it's true, nothing is playing.
            response = self._send_command({"command": ["get_property", "idle-active"]})
            if response and 'data' in response:
                return response['data']
        except Exception:
            pass
        return False
        
    def pause(self):
        self._is_playing_state = not self._is_playing_state
        self._send_command({"command": ["set_property", "pause", not self._is_playing_state]})

    def stop(self):
        self._send_command({"command": ["stop"]})
        self._is_playing_state = False
        self.current_title = None

    def quit(self):
        if self.process:
            self._send_command({"command": ["quit"]})
            try:
                self.process.communicate(timeout=1)
            except:
                self.process.kill()
            self.process = None
        
        if os.path.exists(self.ipc_path):
            try:
                os.remove(self.ipc_path)
            except: pass
            
    def set_volume(self, volume: float):
        self._send_command({"command": ["set_property", "volume", volume]})

    @property
    def is_playing(self):
        return self._is_playing_state
