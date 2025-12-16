from dataclasses import dataclass
from typing import Optional, Dict, Any

@dataclass
class TradeSignal:
    ticker: str
    event_ticker: str
    title: str
    side: str
    price: int
    reward_to_risk: float
    liquidity: int
    volume: int

class MarketStrategy:
    def __init__(
        self, 
        buy_threshold: float = 0.75,
        min_liquidity: int = 100,
        min_volume: int = 10,
        max_spread_cents: int = 10,
        target_categories: Optional[list[str]] = None
    ):
        """
        Initializes the strategy with filters.
        
        :param buy_threshold: Max price (0.0-1.0) to consider buying.
        :param min_liquidity: Minimum liquidity in cents/dollars (depending on API).
        :param min_volume: Minimum volume traded.
        :param max_spread_cents: Maximum allowed difference between Bid and Ask.
        :param target_categories: List of categories to filter by (e.g. ["Economics"]).
        """
        self.buy_threshold = buy_threshold
        self.min_liquidity = min_liquidity
        self.min_volume = min_volume
        self.max_spread_cents = max_spread_cents
        self.target_categories = target_categories or []

    def calculate_reward_to_risk(self, price_cents: int) -> float:
        """
        Calculates the Reward-to-Risk ratio for a standard binary option.
        
        Risk = Price paid
        Reward = Payout (100 cents) - Price paid
        R/R = Reward / Risk
        """
        if price_cents <= 0 or price_cents >= 100:
            return 0.0
        
        risk = price_cents
        reward = 100 - price_cents
        return round(reward / risk, 2)

    def evaluate_market(self, market: Dict[str, Any]) -> Optional[TradeSignal]:
        """
        Analyzes a market to determine if it meets the buying criteria.
        """
        ticker = market.get('ticker')
        event_ticker = market.get('event_ticker', '')
        title = market.get('title', ticker)
        yes_ask = market.get('yes_ask') # Best price to buy 'Yes'
        yes_bid = market.get('yes_bid') # Best price to sell 'Yes'
        
        # Basic data validation
        if not ticker or yes_ask is None or yes_bid is None:
            return None

        # 1. Category Filter
        if self.target_categories:
            category = market.get('category', '').lower()
            if not any(c.lower() in category for c in self.target_categories):
                return None

        # 2. Liquidity & Volume Filter
        # Note: 'liquidity' and 'volume' fields might be 0 for inactive markets
        liquidity = market.get('liquidity', 0)
        volume = market.get('volume', 0)
        
        if liquidity < self.min_liquidity:
            return None
        if volume < self.min_volume:
            return None

        # 3. Spread Filter
        spread = yes_ask - yes_bid
        if spread > self.max_spread_cents:
            return None

        # 4. Price Threshold (Value)
        # Convert threshold to cents
        threshold_cents = int(self.buy_threshold * 100)

        # Check if the 'Yes' contract is available and within our buy range
        # We also ensure yes_ask > 0 to avoid empty order books
        if 0 < yes_ask <= threshold_cents:
            rr_ratio = self.calculate_reward_to_risk(yes_ask)
            
            return TradeSignal(
                ticker=ticker,
                event_ticker=event_ticker,
                title=title,
                side='yes',
                price=yes_ask,
                reward_to_risk=rr_ratio,
                liquidity=liquidity,
                volume=volume
            )

        return None
