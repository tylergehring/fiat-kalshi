# Fiat Kalshi

This repository contains a tool to interact with the [Kalshi](https://kalshi.com/) prediction market API. Its primary goal is to analyze market data to identify optimal betting opportunities and send email notifications when a buy signal is detected.

## Features

- **Kalshi API Integration**: Connects to the Kalshi API to fetch real-time market data.
- **Signal Analysis**: Determines the best price and reward-to-risk ratio for potential bets.
- **Email Notifications**: Automatically sends email alerts when a buy signal is triggered.

## Prerequisites

- A Kalshi account and API credentials.
- Python 3.8+ (Recommended).
- SMTP server details for sending emails (e.g., Gmail, AWS SES).

## Setup

1. Clone the repository:
   ```bash
   git clone https://github.com/yourusername/fiat-kalshi.git
   cd fiat-kalshi
   ```

2. Install dependencies:
   ```bash
   # Example installation command
   pip install -r requirements.txt
   ```

## Configuration

Create a `.env` file in the root directory with the following variables:

```env
# Kalshi Credentials
KALSHI_EMAIL=your_kalshi_email
KALSHI_PASSWORD=your_kalshi_password
KALSHI_API_BASE_URL=https://trading-api.kalshi.com/trade-api/v2

# Email Settings
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USER=your_email@example.com
EMAIL_PASSWORD=your_app_password
RECIPIENT_EMAIL=recipient@example.com

# Strategy Settings
BUY_SIGNAL_THRESHOLD=0.75
```

## Usage

Run the main script to start monitoring markets:

```bash
python main.py
```

## License

[MIT](LICENSE)
