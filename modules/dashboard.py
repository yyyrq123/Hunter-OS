# modules/dashboard.py

"""
Dashboard 数据整合模块。
"""

from modules.hunter_engine import hunter_ai
from modules.market_analyzer import get_market_status
from modules.market_judge import judge_market


def get_dashboard_data() -> dict:
    """获取首页 Dashboard 所需数据。"""

    market = get_market_status()

    try:
        hunter = hunter_ai(market)

    except Exception:
        hunter = {
            "score": 0,
            "advice": "等待更多行情数据",
            "reasons": [],
        }

    try:
        market_status = judge_market(market)

    except Exception:
        market_status = "等待分析"

    return {
        "price": market.get("price"),
        "24h": market.get("24h"),
        "7d": market.get("7d"),
        "30d": market.get("30d"),
        "status": market_status,
        "hunter_score": hunter.get(
            "score",
            0,
        ),
        "hunter_advice": hunter.get(
            "advice",
            "等待分析",
        ),
        "hunter_reasons": hunter.get(
            "reasons",
            [],
        ),
        "market": market,
    }