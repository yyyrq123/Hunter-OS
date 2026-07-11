"""
市场状态判断（文案规则）。
兼容 market.py 统一字段；缺数据时返回「未知」，不抛异常。
"""


def _to_float(value, default=None):
    if value is None:
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _pick_change(market: dict, *keys):
    if not isinstance(market, dict):
        return None
    for key in keys:
        if key in market and market[key] is not None:
            return _to_float(market[key], default=None)
    return None


def judge_market(market):
    """
    根据 30d / 7d / 24h 判断市场阶段文案。
    规则与 0.2.0 保持一致，仅增加安全读取。
    """
    if not isinstance(market, dict):
        return "未知"

    if market.get("ok") is False and market.get("price") is None:
        return "未知"

    change30 = _pick_change(market, "30d", "change_30d")
    change7 = _pick_change(market, "7d", "change_7d")
    change24 = _pick_change(market, "24h", "change_24h")

    # 关键涨跌都没有时
    if change30 is None and change7 is None and change24 is None:
        return "未知"

    # 缺省按 0 参与原逻辑，避免 None 比较报错
    c30 = 0.0 if change30 is None else change30
    c7 = 0.0 if change7 is None else change7
    c24 = 0.0 if change24 is None else change24

    # 大涨后的震荡
    if c30 >= 20:
        if abs(c7) <= 5:
            return "大涨后的震荡"
        return "大涨阶段"

    # 大跌后的震荡
    if c30 <= -20:
        if abs(c7) <= 5:
            return "大跌后的震荡"
        return "大跌阶段"

    # 其它情况
    if abs(c7) <= 3 and abs(c24) <= 1.5:
        return "等待突破"

    if abs(c7) <= 8:
        return "普通震荡"

    return "方向未明确"


if __name__ == "__main__":
    print(judge_market({"30d": 3.3, "7d": 3.2, "24h": 1.6, "ok": True, "price": 1}))