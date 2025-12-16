import os
import sys
import time
from typing import List

# Ensure app modules can be imported
sys.path.append(os.getcwd())

from app.api.client import KalshiClient
from app.analysis.strategy import MarketStrategy, TradeSignal

def main():
    print("Starting Fiat-Kalshi Trading Bot...")
    
    # 1. Initialize Client
    try:
        client = KalshiClient.from_env()
        print(f"Authenticated with Base URL: {client.base_url}")
    except Exception as e:
        print(f"Failed to initialize client: {e}")
        return

    # 2. Initialize Strategy
    # Adjust these parameters as needed
    strategy = MarketStrategy(
        buy_threshold=0.60,       # Look for contracts < 60 cents
        min_liquidity=10,         # Low liquidity filter
        min_volume=0,             # Volume often reports 0 in API summaries
        max_spread_cents=100,     # Relaxed spread for discovery
        target_categories=None    # None = all categories
    )
    print(f"Strategy initialized: Buy < {strategy.buy_threshold*100}c, "
          f"Min Liq: {strategy.min_liquidity}, Min Vol: {strategy.min_volume}")

    # 3. Fetch Markets (with pagination)
    all_markets = []
    cursor = None
    limit = 100
    max_pages = 10  # Safety limit to avoid infinite loops during testing
    page_count = 0

    print("Fetching markets...")
    try:
        while True:
            # Removed status="active" as it caused 400 Bad Request
            response = client.get_markets(limit=limit, cursor=cursor)
            
            if not isinstance(response, dict):
                print(f"Unexpected response format: {response}")
                break
            
            markets = response.get("markets", [])
            cursor = response.get("cursor")
            
            all_markets.extend(markets)
            page_count += 1
            print(f"  Page {page_count}: Fetched {len(markets)} markets. Total: {len(all_markets)}")
            
            if not cursor or page_count >= max_pages:
                break
            
            # Be nice to the API
            time.sleep(0.2)

    except Exception as e:
        print(f"Error fetching markets: {e}")
        if hasattr(e, 'response_body'):
            print(f"Response Body: {e.response_body}")

    print(f"Total markets scanned: {len(all_markets)}")

    # 4. Apply Strategy
    signals: List[TradeSignal] = []
    for market in all_markets:
        signal = strategy.evaluate_market(market)
        if signal:
            signals.append(signal)

    # 5. Rank Results
    # Sort by Reward-to-Risk ratio (descending)
    signals.sort(key=lambda x: x.reward_to_risk, reverse=True)

    # 6. Output
    print(f"\nFound {len(signals)} potential trade opportunities.")
    
    if signals:
        print("\nTop 20 Opportunities:")
        print(f"{'R/R':<6} | {'Price':<6} | {'Liq':<8} | {'Vol':<6} | {'Title'}")
        print("-" * 100)
        
        for sig in signals[:20]:
            # Extract series ticker (e.g. KXMVENBASINGLEGAME from KXMVENBASINGLEGAME-S2025...)
            series_ticker = sig.event_ticker.split('-')[0]
            print(f"{sig.reward_to_risk:<6.2f} | {sig.price:<6} | {sig.liquidity:<8} | {sig.volume:<6} | {sig.title}")
            print(f"         URL: https://kalshi.com/markets/{series_ticker}")
            print("-" * 100)

if __name__ == "__main__":
    main()
