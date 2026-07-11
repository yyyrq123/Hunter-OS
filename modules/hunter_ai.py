"""
猎人 AI：根据 BTC 行情涨跌幅给出研究评分（不是投资建议）。
依赖 modules.market 的统一字段，兼容 24h/change_24h 等。
"""


def _to_float(value, default=None):
    """安全转 float；失败返回 default。"""
    if value is None:
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _pick_change(market: dict, *keys):
    """按候选键名取涨跌幅。"""
    if not isinstance(market, dict):
        return None
    for key in keys:
        if key in market and market[key] is not None:
            return _to_float(market[key], default=None)
    return None


def hunter_ai(market):
    """
    输入: get_market_status() 风格的 dict
    输出: {score, advice, reasons}
    """
    if not isinstance(market, dict):
        return {
            "score": 0,
            "advice": "★★ 等待",
            "reasons": ["行情数据无效"],
        }

    # 行情明确失败时直接返回
    if market.get("ok") is False and market.get("price") is None:
        return {
            "score": 0,
            "advice": "★★ 等待",
            "reasons": [market.get("error") or "行情暂时不可用"],
        }

    change_30d = _pick_change(market, "30d", "change_30d")
    change_7d = _pick_change(market, "7d", "change_7d")
    change_24h = _pick_change(market, "24h", "change_24h")

    score = 0
    reasons = []

    # 大趋势（30 日）
    if change_30d is not None and abs(change_30d) >= 20:
        score += 30
        reasons.append("30天趋势明显")

    # 最近进入震荡（7 日）
    if change_7d is not None and abs(change_7d) <= 5:
        score += 30
        reasons.append("进入震荡")

    # 当天波动较小（24h）
    if change_24h is not None and abs(change_24h) <= 2:
        score += 20
        reasons.append("短线稳定")

    # 数据严重缺失时给提示
    if change_30d is None and change_7d is None and change_24h is None:
        reasons.append("缺少涨跌幅数据")

    if score >= 80:
        advice = "★★★★★ 可以开始制定交易计划"
    elif score >= 60:
        advice = "★★★★ 建议继续观察"
    else:
        advice = "★★ 等待"

    return {
        "score": score,
        "advice": advice,
        "reasons": reasons,
    }


if __name__ == "__main__":
    demo = {
        "ok": True,
        "price": 64000,
        "24h": 1.5,
        "7d": 3.0,
        "30d": 3.0,
    }
    print(hunter_ai(demo))