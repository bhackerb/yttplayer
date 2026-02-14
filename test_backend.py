from backend import YTMClient
from player import Player
import time

def test_search_and_play():
    print("Initializing Client...")
    client = YTMClient()
    print("Searching for 'Daft Punk'...")
    results = client.search("Daft Punk", filter="songs")
    
    if not results:
        print("No results found.")
        return

    first_result = results[0]
    title = first_result['title']
    videoId = first_result['videoId']
    print(f"Found: {title} ({videoId})")

    print("Initializing Player...")
    player = Player()
    # Check skipped as we use subprocess now

    url = f"https://music.youtube.com/watch?v={videoId}"
    print(f"Playing: {url}")
    player.play(url)
    
    # Wait a bit to hear audio
    time.sleep(10)
    player.stop()
    print("Test Complete.")

if __name__ == "__main__":
    test_search_and_play()
