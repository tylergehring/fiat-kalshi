import os
import sys
import json
sys.path.append(os.getcwd())
from app.api.client import KalshiClient

def main():
    client = KalshiClient.from_env()
    event_ticker = "KXMVENBASINGLEGAME-S2025529F25B6D86"
    
    print(f"Fetching event: {event_ticker}")
    try:
        # Fetch a specific market from this event
        # We saw this ticker in the previous output: KXMVENBASINGLEGAME-S2025529F25B6D86-something
        # Let's just fetch the event and look at the first market in it
        status, payload = client.request("GET", f"/events/{event_ticker}")
        print(f"Status: {status}")
        if isinstance(payload, dict):
            event = payload.get("event", {})
            print(f"Event keys: {event.keys()}")
            markets = event.get("markets", [])
            print(f"Markets count: {len(markets)}")
            if markets:
                m = markets[0]
                print("\nSample Market:")
                print(json.dumps(m, indent=2))
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    main()
