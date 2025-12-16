# Fiat Kalshi

This repository contains a tool to interact with the [Kalshi](https://kalshi.com/) prediction market API. Its primary goal is to analyze market data to identify optimal betting opportunities and send email notifications when a buy signal is detected.

## Features

- **Kalshi API Integration**: Connects to the Kalshi API using secure RSA key-based authentication.
- **Smart Signal Analysis**: Scans thousands of markets to find opportunities with favorable Reward-to-Risk ratios.
- **Advanced Filtering**: Filters markets by liquidity, volume, and spread to avoid low-quality opportunities.
- **Direct Links**: Generates direct URLs to the Kalshi app for quick access to identified markets.

## Prerequisites

- A Kalshi account and API credentials (RSA Key ID and Private Key).
- Python 3.8+ (Recommended).

## Setup

1. Clone the repository:
   ```bash
   git clone https://github.com/yourusername/fiat-kalshi.git
   cd fiat-kalshi
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Configuration

Create a `.env` file in the root directory with the following variables:

```env
# Kalshi API Configuration
KALSHI_API_BASE_URL=https://api.elections.kalshi.com/trade-api/v2

# Authentication (RSA Key - Recommended)
KALSHI_API_KEY_ID=your_key_id_here
KALSHI_API_PRIVATE_KEY_FILE=/path/to/your/kalshi.key

# Authentication (Legacy - Email/Password)
# KALSHI_EMAIL=your_email
# KALSHI_PASSWORD=your_password
```

## Usage

Run the main script to scan the markets:

```bash
python3 main.py
```

The script will:
1. Authenticate with Kalshi.
2. Fetch active markets (scanning multiple pages).
3. Apply strategy filters (Liquidity, Volume, Spread, Price).
4. Rank opportunities by Reward-to-Risk ratio.
5. Print a table of the top 20 opportunities with direct links.

## License

[MIT](LICENSE)
