# modules/advice.py


def get_advice(level: str) -> str:
    """根据评分等级生成研究建议。"""

    advice_map = {
        "A+": "🟢 条件较完整，可以准备交易计划",
        "B": "🟡 条件一般，等待进一步确认",
        "C": "⚪ 继续观察市场",
        "D": "🔴 条件不足，暂不交易",
    }

    return advice_map.get(
        str(level).upper(),
        "⚪ 暂无建议",
    )