import json
import sys

def setup():
    print("Setting up YouTube Music Authentication (Browser Headers Method)")
    print("To get your headers:")
    print("1. Open Chrome/Firefox and go to music.youtube.com")
    print("2. Open Developer Tools (F12) -> Network tab")
    print("3. Search for 'browse' or similar request")
    print("4. Right click -> Copy -> Copy Request Headers")
    print("5. Paste the headers below. When done, press Enter then Ctrl+D (EOF).")
    
    try:
        # Read all input from stdin
        print("\nPaste headers now:\n")
        raw_headers = sys.stdin.read()
        
        headers = {}
        for line in raw_headers.split('\n'):
            if ':' in line:
                key, value = line.split(':', 1)
                headers[key.strip()] = value.strip()
                
        if not headers:
            print("No headers found. Please try again.")
            return

        with open("headers_auth.json", "w") as f:
            json.dump(headers, f, indent=4)
            
        print("\nSuccess! 'headers_auth.json' has been created.")
        print("Restart the player to use your account.")
        
    except Exception as e:
        print(f"\nError during setup: {e}")

if __name__ == "__main__":
    setup()
