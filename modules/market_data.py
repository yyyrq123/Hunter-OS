# modules/market_data.py

"""
BTC/USDT 行情数据模块。

功能：
1. 获取 BTC 当前价格；
2. 获取 24 小时行情；
3. 获取 Binance K 线数据；
4. 对请求结果进行基础数据转换。

这里只读取公开行情，不会自动下单。
"""

from typing import Any

import pandas as pd
import requests
import streamlit as st


BINANCE_API_URL = "https://api.binance.com"

SYMBOL = "BTCUSDT"

SUPPORTED_INTERVALS = {
    "1m",
    "3m",
    "5m",
    "15m",
    "30m",
    "1h",
    "2h",
    "4h",
    "6h",
    "8h",
    "12h",
    "1d",
    "3d",
    "1w",
}


def request_binance(
    endpoint: str,
    params: dict[str, Any] | None = None,
) -> Any:
    """请求 Binance 公开接口。"""

    url = BINANCE_API_URL + endpoint

    try:
        response = requests.get(
            url,
            params=params,
            timeout=10,
        )

        response.raise_for_status()

        data = response.json()

    except requests.RequestException as error:
        raise RuntimeError(
            f"无法连接 Binance 行情接口：{error}"
        ) from error

    except ValueError as error:
        raise RuntimeError(
            "Binance 返回的数据不是有效 JSON。"
        ) from error

    if isinstance(data, dict) and data.get("code"):
        raise RuntimeError(
            f"Binance 接口返回错误：{data}"
        )

    return data


@st.cache_data(
    ttl=5,
    show_spinner=False,
)
def get_market_snapshot() -> dict[str, Any]:
    """
    获取 BTC/USDT 最新行情。

    返回：
    price：当前价格
    change_24h：24小时涨跌幅
    high_24h：24小时最高价
    low_24h：24小时最低价
    volume_24h：24小时成交量
    """

    data = request_binance(
        "/api/v3/ticker/24hr",
        params={
            "symbol": SYMBOL,
        },
    )

    return {
        "symbol": SYMBOL,
        "price": float(data["lastPrice"]),
        "change_24h": float(
            data["priceChangePercent"]
        ),
        "high_24h": float(
            data["highPrice"]
        ),
        "low_24h": float(
            data["lowPrice"]
        ),
        "volume_24h": float(
            data["volume"]
        ),
    }


def get_btc_price() -> float:
    """兼容旧代码，获取 BTC 当前价格。"""

    snapshot = get_market_snapshot()

    return float(snapshot["price"])


@st.cache_data(
    ttl=5,
    show_spinner=False,
)
def get_klines(
    interval: str = "1h",
    limit: int = 100,
) -> pd.DataFrame:
    """
    获取 BTC/USDT K 线数据。

    interval 示例：
    1m、5m、15m、1h、4h、1d

    limit：
    获取多少根 K 线，最大 500。
    """

    if interval not in SUPPORTED_INTERVALS:
        raise ValueError(
            f"不支持的 K 线周期：{interval}"
        )

    try:
        limit = int(limit)
    except (TypeError, ValueError) as error:
        raise ValueError(
            "K线数量必须是整数。"
        ) from error

    limit = max(10, min(limit, 500))

    data = request_binance(
        "/api/v3/klines",
        params={
            "symbol": SYMBOL,
            "interval": interval,
            "limit": limit,
        },
    )

    if not isinstance(data, list) or not data:
        raise RuntimeError(
            "Binance 没有返回有效的 K 线数据。"
        )

    columns = [
        "open_time",
        "open",
        "high",
        "low",
        "close",
        "volume",
        "close_time",
        "quote_volume",
        "trade_count",
        "taker_buy_volume",
        "taker_buy_quote_volume",
        "ignore",
    ]

    df = pd.DataFrame(
        data,
        columns=columns,
    )

    # 时间转换
    df["open_time"] = pd.to_datetime(
        df["open_time"],
        unit="ms",
    )

    df["close_time"] = pd.to_datetime(
        df["close_time"],
        unit="ms",
    )

    # 数字列转换
    numeric_columns = [
        "open",
        "high",
        "low",
        "close",
        "volume",
        "quote_volume",
        "trade_count",
        "taker_buy_volume",
        "taker_buy_quote_volume",
    ]

    for column in numeric_columns:
        df[column] = pd.to_numeric(
            df[column],
            errors="coerce",
        )

    return df