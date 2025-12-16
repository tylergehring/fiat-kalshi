import os
import sys

# Add the current directory to sys.path so we can import app
sys.path.append(os.getcwd())

from app.api.client import KalshiClient

def load_env_file(filepath=".env"):
    """Simple .env loader since python-dotenv might not be installed."""
    if not os.path.exists(filepath):
        print(f"No {filepath} file found.")
        return

    print(f"Loading environment from {filepath}...")
    with open(filepath, "r") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" in line:
                key, value = line.split("=", 1)
                # Remove quotes if present
                key = key.strip()
                value = value.strip()
                if (value.startswith('"') and value.endswith('"')) or \
                   (value.startswith("'") and value.endswith("'")):
                    value = value[1:-1]
                
                if key and not os.environ.get(key):
                    os.environ[key] = value

def main():
    load_env_file()
    
    try:
        print("Initializing KalshiClient from environment...")
        client = KalshiClient.from_env()
        
        # Override base URL if it's the old one, just for testing
        if "trading-api.kalshi.com" in client.base_url:
            print("Detected old base URL. Switching to https://api.elections.kalshi.com/trade-api/v2 for this test.")
            client.base_url = "https://api.elections.kalshi.com/trade-api/v2"
            
        print(f"Using Base URL: {client.base_url}")
        
        # Check if we have credentials
        if client.auth.token:
            print("  - Found API Token")
        elif client.auth.email and client.auth.password:
            print("  - Found Email/Password")
            print("  - Attempting login...")
            client.login()
            print("  - Login successful!")
        elif client.auth.key_id and client.auth.private_key:
            print("  - Found API Key ID and Private Key")
        else:
            print("  - No credentials found in environment variables.")
            print("    Please set KALSHI_API_TOKEN, or KALSHI_EMAIL/KALSHI_PASSWORD, or KALSHI_API_KEY_ID/KALSHI_API_PRIVATE_KEY_FILE")
            return

        print("\nTesting connection by fetching markets (limit=3)...")
        markets = client.get_markets(limit=3)
        
        if isinstance(markets, dict):
            print("Success! Received response.")
            # Kalshi API usually returns {'markets': [...]} or similar
            if 'markets' in markets:
                print(f"Found {len(markets['markets'])} markets.")
                # Print the first market in detail to see fields
                if len(markets['markets']) > 0:
                    print("\nSample Market Data:")
                    import json
                    print(json.dumps(markets['markets'][0], indent=2))
                
                for m in markets['markets']:
                    print(f"  - {m.get('ticker')}: {m.get('title')}")
            else:
                print("Response keys:", markets.keys())
        else:
            print("Received non-dict response:", markets)

    except Exception as e:
        print(f"\nError occurred: {e}")
        if hasattr(e, 'response_body'):
            print(f"Response Body: {e.response_body}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
