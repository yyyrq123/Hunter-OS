"""
Hunter-OS 行情模块 —— 唯一真正请求 API 的入口。
其他模块请：
    from modules.market import get_market_status, get_btc_price
不要再各自写 requests 打 CoinGecko。
"""

from __future__ import annotations

import time
from typing import Any

import requests

COINGECKO_URL = "https://api.coingecko.com/api/v3/coins/bitcoin"
REQUEST_TIMEOUT = 10
CACHE_SECONDS = 60

_cache: dict[str, Any] = {
    "ts": 0.0,
    "data": None,
}


def _empty_result(error: str = "") -> dict[str, Any]:
    """失败时的统一结构，保证页面能渲染。"""
    return {
        "ok": False,
        "price": None,
        "change_24h": None,
        "change_7d": None,
        "change_30d": None,
        # 兼容旧字段
        "24h": None,
        "7d": None,
        "30d": None,
        "market_status": "未知",
        "source": "coingecko",
        "error": error,
    }


def _judge_simple_status(change_24h: float | None, change_7d: float | None) -> str:
    """
    模块内极简状态（偏多/偏空/震荡/未知）。
    更复杂的判断仍可由 market_judge.judge_market 负责。
    """
    if change_24h is None and change_7d is None:
        return "未知"

    c24 = float(change_24h) if change_24h is not None else 0.0
    c7 = float(change_7d) if change_7d is not None else 0.0

    if c7 >= 5 and c24 >= 0:
        return "偏多"
    if c7 <= -5 and c24 <= 0:
        return "偏空"
    if abs(c24) < 1.5 and abs(c7) < 5:
        return "震荡"
    if c24 >= 3 or c7 >= 3:
        return "偏多"
    if c24 <= -3 or c7 <= -3:
        return "偏空"
    return "震荡"


def get_market_status(use_cache: bool = True) -> dict[str, Any]:
    """
    获取 BTC 行情（统一返回）。

    成功:
    {
        "ok": True,
        "price": 95000.0,
        "change_24h": 1.2,
        "change_7d": -2.3,
        "change_30d": 8.0,
        "24h": 1.2,
        "7d": -2.3,
        "30d": 8.0,
        "market_status": "震荡",
        "source": "coingecko",
        "error": "",
    }
    """
    now = time.time()
    if use_cache and _cache["data"] is not None and (now - _cache["ts"]) < CACHE_SECONDS:
        return dict(_cache["data"])

    params = {
        "localization": "false",
        "tickers": "false",
        "market_data": "true",
        "community_data": "false",
        "developer_data": "false",
        "sparkline": "false",
    }

    try:
        response = requests.get(COINGECKO_URL, params=params, timeout=REQUEST_TIMEOUT)
        response.raise_for_status()
        data = response.json()
    except requests.Timeout:
        return _empty_result("请求超时：无法连接 CoinGecko")
    except requests.RequestException as e:
        return _empty_result(f"网络错误：{e}")
    except ValueError:
        return _empty_result("返回内容不是合法 JSON")

    if not isinstance(data, dict) or "market_data" not in data:
        return _empty_result(f"CoinGecko 返回异常：{data}")

    market = data["market_data"]
    try:
        price = market["current_price"]["usd"]
        change_24h = market.get("price_change_percentage_24h")
        change_7d = market.get("price_change_percentage_7d")
        change_30d = market.get("price_change_percentage_30d")
    except (KeyError, TypeError) as e:
        return _empty_result(f"字段解析失败：{e}")

    result = {
        "ok": True,
        "price": price,
        "change_24h": change_24h,
        "change_7d": change_7d,
        "change_30d": change_30d,
        "24h": change_24h,
        "7d": change_7d,
        "30d": change_30d,
        "market_status": _judge_simple_status(change_24h, change_7d),
        "source": "coingecko",
        "error": "",
    }

    _cache["ts"] = now
    _cache["data"] = result
    return dict(result)


def get_btc_price(use_cache: bool = True) -> float | None:
    """兼容旧代码：只返回价格；失败返回 None。"""
    data = get_market_status(use_cache=use_cache)
    return data.get("price")


if __name__ == "__main__":
    info = get_market_status(use_cache=False)
    print(info)
    print("price only:", get_btc_price(use_cache=True))