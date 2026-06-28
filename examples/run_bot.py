"""AgTrade Example: Run the trading bot with a simulated exchange.

This example shows how to run AgTrade without real API keys
using the paper/testnet mode.

Usage:
    python examples/run_bot.py

Make sure you've set up your .env file (copy from .env.example).
"""

import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agtrade.main import main

if __name__ == "__main__":
    print("Starting AgTrade trading bot...")
    print("Press Ctrl+C to stop")
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nBot stopped by user")
