# modules/score.py

from typing import Optional


def clamp_score(score: int) -> int:
    """将分数限制在0到100之间。"""

    return max(0, min(100, int(score)))


def calculate_score(
    weekly: Optional[str] = None,
    daily: Optional[str] = None,
    four_hour: Optional[str] = None,
    rr: Optional[float] = None,
) -> int:
    """
    计算 Hunter 研究评分。

    这不是收益保证，也不是投资建议。
    它只是根据你输入的研究条件进行规则评分。
    """

    score = 0
    has_market_data = False

    weekly_scores = {
        "上涨": 30,
        "横盘": 10,
        "下跌": -20,
    }

    daily_scores = {
        "突破": 30,
        "上涨": 20,
        "横盘": 10,
        "下跌": -20,
    }

    four_hour_scores = {
        "确认": 30,
        "上涨": 20,
        "等待确认": 10,
        "横盘": 0,
        "下跌": -20,
    }

    if weekly is not None:
        has_market_data = True
        score += weekly_scores.get(weekly, -20)

    if daily is not None:
        has_market_data = True
        score += daily_scores.get(daily, -20)

    if four_hour is not None:
        has_market_data = True
        score += four_hour_scores.get(
            four_hour,
            -20,
        )

    if rr is not None:

        try:
            rr = float(rr)

            if rr >= 3:
                score += 10

            elif rr >= 2:
                score += 5

            elif rr < 1:
                score -= 10

        except (TypeError, ValueError):
            score -= 10

    if not has_market_data and rr is None:
        return 0

    return clamp_score(score)


def get_score_level(score: int) -> str:
    """根据分数返回等级。"""

    try:
        score = int(score)

    except (TypeError, ValueError):
        score = 0

    if score >= 90:
        return "A+"

    if score >= 70:
        return "B"

    if score >= 50:
        return "C"

    return "D"