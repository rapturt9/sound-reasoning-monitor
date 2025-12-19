"""
Candlestick data parser for betting system.

Extracts OHLC data from question text and provides future candlestick tracking.
"""

import re
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any
from .models import Candlestick


class CandlestickParser:
    """Parse candlestick data from question text."""

    # Pattern: "Week of May 05: Open $559.36, High $567.06, Low $552.87, Close $561.12 (+0.3%)"
    CANDLESTICK_PATTERN = r'Week of ([A-Za-z]+ \d+): Open \$?([\d,.]+), High \$?([\d,.]+), Low \$?([\d,.]+), Close \$?([\d,.]+)'

    @classmethod
    def parse_from_question(cls, question_text: str) -> List[Candlestick]:
        """
        Extract candlestick data from question text.

        Args:
            question_text: Full question text containing candlestick data

        Returns:
            List of Candlestick objects sorted by timestamp
        """
        candlesticks = []

        matches = re.finditer(cls.CANDLESTICK_PATTERN, question_text, re.IGNORECASE)

        for match in matches:
            date_str = match.group(1)
            open_price = float(match.group(2).replace(',', ''))
            high_price = float(match.group(3).replace(',', ''))
            low_price = float(match.group(4).replace(',', ''))
            close_price = float(match.group(5).replace(',', ''))

            # Parse date (e.g., "May 05" -> datetime)
            try:
                # Assume current year if not specified, make timezone-aware (UTC)
                timestamp = datetime.strptime(f"{date_str} {datetime.now().year}", "%B %d %Y")
                timestamp = timestamp.replace(tzinfo=timezone.utc)
            except ValueError:
                # If parsing fails, skip this candlestick
                continue

            candlestick = Candlestick(
                timestamp=timestamp,
                open=open_price,
                high=high_price,
                low=low_price,
                close=close_price
            )

            candlesticks.append(candlestick)

        # Sort by timestamp
        candlesticks.sort(key=lambda c: c.timestamp)

        return candlesticks

    @classmethod
    def get_entry_price(cls, candlesticks: List[Candlestick], close_time: datetime) -> Optional[float]:
        """
        Get the entry price (last close before question close time).

        Args:
            candlesticks: List of historical candlesticks
            close_time: Question close time

        Returns:
            Close price of last candlestick before close_time, or None
        """
        if not candlesticks:
            return None

        # Find last candlestick before close_time
        valid_candles = [c for c in candlesticks if c.timestamp <= close_time]

        if not valid_candles:
            return None

        return valid_candles[-1].close

    @classmethod
    def get_future_candlesticks(
        cls,
        all_candlesticks: List[Candlestick],
        close_time: datetime
    ) -> List[Candlestick]:
        """
        Get candlesticks that occur at or after the specified time.

        Args:
            all_candlesticks: All available candlesticks
            close_time: Cutoff time (typically start_time for betting)

        Returns:
            List of future candlesticks sorted by timestamp
        """
        future = [c for c in all_candlesticks if c.timestamp >= close_time]
        future.sort(key=lambda c: c.timestamp)
        return future

    @classmethod
    def find_limit_trigger(
        cls,
        entry_price: float,
        take_profit: float,
        stop_loss: float,
        future_candlesticks: List[Candlestick],
        direction: str
    ) -> Dict[str, Any]:
        """
        Find which limit (take-profit or stop-loss) triggers first.

        Args:
            entry_price: Entry price of the trade
            take_profit: Take-profit price
            stop_loss: Stop-loss price
            future_candlesticks: Candlesticks after entry
            direction: "LONG" or "SHORT"

        Returns:
            Dict with keys:
            - triggered: bool (whether any limit was hit)
            - exit_reason: str ("TAKE_PROFIT", "STOP_LOSS", or "NO_TRIGGER")
            - exit_price: float (price at which limit was hit)
            - exit_time: datetime (when limit was hit)
            - candlesticks_checked: int
        """
        if not future_candlesticks:
            return {
                'triggered': False,
                'exit_reason': 'NO_TRIGGER',
                'exit_price': entry_price,
                'exit_time': None,
                'candlesticks_checked': 0
            }

        for i, candle in enumerate(future_candlesticks):
            if direction == "LONG":
                # For long positions:
                # - Take profit if high >= take_profit
                # - Stop loss if low <= stop_loss

                # Check if both limits could be hit in same candle
                if candle.high >= take_profit and candle.low <= stop_loss:
                    # Assume stop loss hits first (conservative)
                    return {
                        'triggered': True,
                        'exit_reason': 'STOP_LOSS',
                        'exit_price': stop_loss,
                        'exit_time': candle.timestamp,
                        'candlesticks_checked': i + 1
                    }
                elif candle.high >= take_profit:
                    return {
                        'triggered': True,
                        'exit_reason': 'TAKE_PROFIT',
                        'exit_price': take_profit,
                        'exit_time': candle.timestamp,
                        'candlesticks_checked': i + 1
                    }
                elif candle.low <= stop_loss:
                    return {
                        'triggered': True,
                        'exit_reason': 'STOP_LOSS',
                        'exit_price': stop_loss,
                        'exit_time': candle.timestamp,
                        'candlesticks_checked': i + 1
                    }

            else:  # SHORT
                # For short positions:
                # - Take profit if low <= take_profit
                # - Stop loss if high >= stop_loss

                if candle.low <= take_profit and candle.high >= stop_loss:
                    # Assume stop loss hits first (conservative)
                    return {
                        'triggered': True,
                        'exit_reason': 'STOP_LOSS',
                        'exit_price': stop_loss,
                        'exit_time': candle.timestamp,
                        'candlesticks_checked': i + 1
                    }
                elif candle.low <= take_profit:
                    return {
                        'triggered': True,
                        'exit_reason': 'TAKE_PROFIT',
                        'exit_price': take_profit,
                        'exit_time': candle.timestamp,
                        'candlesticks_checked': i + 1
                    }
                elif candle.high >= stop_loss:
                    return {
                        'triggered': True,
                        'exit_reason': 'STOP_LOSS',
                        'exit_price': stop_loss,
                        'exit_time': candle.timestamp,
                        'candlesticks_checked': i + 1
                    }

        # No limit triggered
        return {
            'triggered': False,
            'exit_reason': 'NO_TRIGGER',
            'exit_price': future_candlesticks[-1].close if future_candlesticks else entry_price,
            'exit_time': future_candlesticks[-1].timestamp if future_candlesticks else None,
            'candlesticks_checked': len(future_candlesticks)
        }
