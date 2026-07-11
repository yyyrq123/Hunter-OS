# modules/hunter_engine.py

"""
Hunter AI 研究评分引擎。

根据市场行情数据生成研究评分和建议。
这里只做辅助分析，不会自动下单，也不构成投资建议。
"""


def safe_float(value, default=0.0):
    """安全地把数据转换为数字。"""

    try:
        if value is None:
            return default

        return float(value)

    except (TypeError, ValueError):
        return default


def hunter_ai(market):
    """
    根据市场数据生成 Hunter 研究结果。

    market 需要包含：

    price
    24h
    7d
    30d

    返回：

    score
    advice
    reasons
    """

    if not isinstance(market, dict):
        return {
            "score": 0,
            "advice": "暂无足够行情数据，建议继续观察。",
            "reasons": [
                "行情数据格式无效。",
            ],
        }

    change_24h = safe_float(
        market.get("24h")
    )

    change_7d = safe_float(
        market.get("7d")
    )

    change_30d = safe_float(
        market.get("30d")
    )

    price = safe_float(
        market.get("price")
    )

    score = 50
    reasons = []

    # 当前价格检查
    if price <= 0:
        score -= 20
        reasons.append(
            "当前价格数据无效。"
        )
    else:
        reasons.append(
            f"当前 BTC 价格：{price:,.2f} USDT。"
        )

    # 24小时趋势
    if change_24h > 2:
        score += 10
        reasons.append(
            f"24小时涨幅较明显：{change_24h:.2f}%。"
        )

    elif change_24h < -2:
        score -= 10
        reasons.append(
            f"24小时跌幅较明显：{change_24h:.2f}%。"
        )

    else:
        reasons.append(
            f"24小时波动较小：{change_24h:.2f}%。"
        )

    # 7天趋势
    if change_7d > 5:
        score += 15
        reasons.append(
            f"近7天走势偏强：{change_7d:.2f}%。"
        )

    elif change_7d < -5:
        score -= 15
        reasons.append(
            f"近7天走势偏弱：{change_7d:.2f}%。"
        )

    elif market.get("7d") is None:
        reasons.append(
            "暂时没有有效的7天历史数据。"
        )

    else:
        reasons.append(
            f"近7天走势中性：{change_7d:.2f}%。"
        )

    # 30天趋势
    if change_30d > 10:
        score += 15
        reasons.append(
            f"近30天走势偏强：{change_30d:.2f}%。"
        )

    elif change_30d < -10:
        score -= 15
        reasons.append(
            f"近30天走势偏弱：{change_30d:.2f}%。"
        )

    elif market.get("30d") is None:
        reasons.append(
            "暂时没有有效的30天历史数据。"
        )

    else:
        reasons.append(
            f"近30天走势中性：{change_30d:.2f}%。"
        )

    score = max(
        0,
        min(100, int(score)),
    )

    if score >= 80:
        advice = (
            "条件相对积极，但仍需结合关键位置和盈亏比确认。"
        )

    elif score >= 60:
        advice = (
            "行情条件一般，建议继续等待确认。"
        )

    elif score >= 40:
        advice = (
            "当前方向不够明确，建议观察，不急于交易。"
        )

    else:
        advice = (
            "当前条件不足，建议保持观望。"
        )

    return {
        "score": score,
        "advice": advice,
        "reasons": reasons,
    }