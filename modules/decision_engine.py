"""
Hunter Decision Engine

BTC 交易研究决策引擎。
这里只做规则检查，不会自动下单，也不构成投资建议。

注意：
- 本模块不请求行情 API。
- 行情请用 modules.market.get_market_status。
- 市场文案请用 modules.market_judge.judge_market。
"""

from __future__ import annotations

import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from modules.rules import (
    MIN_CONSOLIDATION_DAYS,
    MIN_PROFIT_SPACE,
)


MIN_RR = 2.0

# 行情判断文案 → 表单可选值
# 表单选项：大涨结束 / 大跌结束 / 都不是
STATUS_TO_FORM_TREND = {
    "大涨后的震荡": "大涨结束",
    "大跌后的震荡": "大跌结束",
}

# 仅这些行情阶段建议开始「结束段」研究
RESEARCHABLE_STATUSES = set(STATUS_TO_FORM_TREND.keys())


def make_result(
    passed,
    step,
    title,
    result,
    reason,
    next_action,
):
    """统一生成决策结果。"""
    return {
        "pass": passed,
        "step": step,
        "title": title,
        "result": result,
        "reason": reason,
        "next": next_action,
    }


def suggest_form_trend(status: str) -> str:
    """
    把 market_judge 的状态，映射成表单 radio 可用值。

    返回：
    - 大涨结束
    - 大跌结束
    - 都不是
    """
    if not status:
        return "都不是"
    return STATUS_TO_FORM_TREND.get(str(status).strip(), "都不是")


def suggest_trend_from_market_status(status: str) -> str:
    """
    兼容旧名。
    注意：现在返回的是「表单 trend」值，不是 market_judge 原文。
    """
    return suggest_form_trend(status)


def analyze(
    trend,
    days,
    location,
    space,
    rr,
):
    """
    按照 Hunter 规则逐步检查交易研究条件。

    检查顺序：
    1. 市场环境
    2. 震荡时间
    3. 关键位置
    4. 利润空间
    5. 盈亏比
    """

    # ==========================
    # Step 1：市场环境
    # ==========================
    if not trend or trend == "都不是":
        return make_result(
            passed=False,
            step=1,
            title="市场环境",
            result="⌛ 继续等待",
            reason="当前市场没有出现符合研究条件的行情。",
            next_action="等待大涨结束或大跌结束后的机会。",
        )

    # ==========================
    # Step 2：震荡时间
    # ==========================
    try:
        days = float(days)
    except (TypeError, ValueError):
        return make_result(
            passed=False,
            step=2,
            title="震荡确认",
            result="❌ 数据无效",
            reason="震荡天数必须是数字。",
            next_action="请输入正确的震荡天数。",
        )

    if days < MIN_CONSOLIDATION_DAYS:
        return make_result(
            passed=False,
            step=2,
            title="震荡确认",
            result="⌛ 继续等待",
            reason=(
                f"震荡时间不足，当前为 {days:.0f} 天，"
                f"至少需要 {MIN_CONSOLIDATION_DAYS} 天。"
            ),
            next_action="等待市场继续消化。",
        )

    # ==========================
    # Step 3：关键位置
    # ==========================
    if not location or location == "都不是":
        return make_result(
            passed=False,
            step=3,
            title="关键位置",
            result="⌛ 继续等待",
            reason="当前价格还没有来到关键支撑或阻力位置。",
            next_action="等待价格来到关键位置。",
        )

    # ==========================
    # Step 4：利润空间
    # ==========================
    try:
        space = float(space)
    except (TypeError, ValueError):
        return make_result(
            passed=False,
            step=4,
            title="利润空间",
            result="❌ 数据无效",
            reason="利润空间必须是数字。",
            next_action="请检查当前价格和目标价格。",
        )

    if space <= 0:
        return make_result(
            passed=False,
            step=4,
            title="利润空间",
            result="❌ 放弃交易",
            reason="利润空间必须大于 0。",
            next_action="重新设置目标价格。",
        )

    if space < MIN_PROFIT_SPACE:
        return make_result(
            passed=False,
            step=4,
            title="利润空间",
            result="❌ 放弃交易",
            reason=(
                f"当前利润空间为 {space:,.0f} 美元，"
                f"不足最低要求 {MIN_PROFIT_SPACE:,.0f} 美元。"
            ),
            next_action="等待更大的波动空间。",
        )

    # ==========================
    # Step 5：盈亏比
    # ==========================
    try:
        rr = float(rr)
    except (TypeError, ValueError):
        return make_result(
            passed=False,
            step=5,
            title="盈亏比",
            result="❌ 数据无效",
            reason="盈亏比必须是数字。",
            next_action="请检查止损金额和利润空间。",
        )

    if rr <= 0:
        return make_result(
            passed=False,
            step=5,
            title="盈亏比",
            result="❌ 放弃交易",
            reason="盈亏比必须大于 0。",
            next_action="重新设置目标价格和止损金额。",
        )

    if rr < MIN_RR:
        return make_result(
            passed=False,
            step=5,
            title="盈亏比",
            result="❌ 放弃交易",
            reason=(
                f"当前盈亏比为 {rr:.2f}，"
                f"低于最低要求 {MIN_RR:.2f}。"
            ),
            next_action="重新寻找更合理的止损位置。",
        )

    # ==========================
    # 全部通过
    # ==========================
    return make_result(
        passed=True,
        step=6,
        title="Hunter Decision",
        result="✅ 可以制定交易计划",
        reason=(
            "市场环境、震荡时间、关键位置、"
            "利润空间和盈亏比均符合要求。"
        ),
        next_action="等待确认 K 线，再考虑执行交易。",
    )


if __name__ == "__main__":
    from pprint import pprint

    print("=== 表单趋势建议 ===")
    for s in [
        "大涨后的震荡",
        "大跌后的震荡",
        "普通震荡",
        "大涨阶段",
        "",
    ]:
        print(s, "->", suggest_form_trend(s))

    print("\n=== analyze 抽样 ===")
    pprint(analyze("都不是", 10, "支撑", 3000, 2.5))
    pprint(analyze("大涨结束", 20, "支撑", 5000, 3.0))