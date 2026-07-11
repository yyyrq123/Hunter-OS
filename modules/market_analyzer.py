# modules/market_analyzer.py

"""
BTC 市场状态分析模块。

当前版本使用 Binance 公开行情数据，
计算当前价格、24小时、7天和30天涨跌幅。
"""

from typing import Optional

from modules.market_data import (
    get_klines,
    get_market_snapshot,
)


def calculate_period_change(
    close_prices,
    days: int,
) -> Optional[float]:
    """根据日线收盘价计算指定天数涨跌幅。"""

    if close_prices is None:
        return None

    if len(close_prices) <= days:
        return None

    old_price = float(
        close_prices.iloc[-(days + 1)]
    )

    latest_price = float(
        close_prices.iloc[-1]
    )

    if old_price <= 0:
        return None

    return (
        (latest_price - old_price)
        / old_price
        * 100
    )


def get_market_status() -> dict:
    """获取完整市场状态。"""

    snapshot = get_market_snapshot()

    result = {
        "price": snapshot["price"],
        "24h": snapshot["change_24h"],
        "7d": None,
        "30d": None,
        "high_24h": snapshot["high_24h"],
        "low_24h": snapshot["low_24h"],
        "volume_24h": snapshot["volume_24h"],
    }

    try:
        daily_df = get_klines(
            interval="1d",
            limit=31,
        )

        result["7d"] = calculate_period_change(
            daily_df["close"],
            days=7,
        )

        result["30d"] = calculate_period_change(
            daily_df["close"],
            days=30,
        )

    except Exception:
        # 即使历史数据暂时失败，
        # 当前价格和24小时数据仍然可以使用。
        result["7d"] = None
        result["30d"] = None

    return result