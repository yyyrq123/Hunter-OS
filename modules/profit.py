"""
Hunter-OS 利润空间与盈亏比（唯一计算入口）

当前产品模型（与页面一致）：
- current_price : 当前/入场参考价
- target_price  : 目标价
- stop_loss     : 止损空间（美元金额，不是止损价）

公式：
- profit_space = abs(target_price - current_price)
- risk         = stop_loss
- rr           = profit_space / stop_loss

不构成投资建议，仅供研究记录。
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from modules.rules import (
    BEST_PROFIT_SPACE,
    GOOD_PROFIT_SPACE,
    MIN_PROFIT_SPACE,
)

# 与 decision_engine 保持一致
MIN_RR = 2.0


def _to_float(value: Any, field_name: str) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        raise ValueError(f"{field_name}必须是数字。")


def profit_space_level(space: float) -> str:
    """
    利润空间等级（对照 rules）：
    - insufficient < 4000
    - base        >= 4000
    - good        >= 6000
    - best        >= 10000
    """
    if space >= BEST_PROFIT_SPACE:
        return "best"
    if space >= GOOD_PROFIT_SPACE:
        return "good"
    if space >= MIN_PROFIT_SPACE:
        return "base"
    return "insufficient"


def calc_profit_rr(
    current_price: Any,
    target_price: Any,
    stop_loss: Any,
) -> dict[str, Any]:
    """
    计算利润空间与盈亏比。

    成功示例:
    {
        "ok": True,
        "current_price": 64000.0,
        "target_price": 70000.0,
        "stop_loss": 2000.0,
        "profit_space": 6000.0,
        "risk": 2000.0,
        "rr": 3.0,
        "space_ok": True,
        "rr_ok": True,
        "level": "good",
        "message": "利润空间良好，盈亏比达标",
        "error": "",
        "errors": [],
    }
    """
    errors: list[str] = []

    try:
        current = _to_float(current_price, "当前价格")
        target = _to_float(target_price, "目标价格")
        risk = _to_float(stop_loss, "止损空间")
    except ValueError as e:
        return {
            "ok": False,
            "current_price": None,
            "target_price": None,
            "stop_loss": None,
            "profit_space": None,
            "risk": None,
            "rr": None,
            "space_ok": False,
            "rr_ok": False,
            "level": "insufficient",
            "message": str(e),
            "error": str(e),
            "errors": [str(e)],
        }

    if current <= 0:
        errors.append("当前价格必须大于0。")
    if target <= 0:
        errors.append("目标价格必须大于0。")
    if risk <= 0:
        errors.append("止损空间必须大于0。")

    space = abs(target - current)

    if space <= 0:
        errors.append("当前价格和目标价格不能相同。")

    rr = None
    if risk > 0 and space > 0:
        rr = space / risk

    if errors:
        return {
            "ok": False,
            "current_price": current,
            "target_price": target,
            "stop_loss": risk,
            "profit_space": space if space > 0 else None,
            "risk": risk if risk > 0 else None,
            "rr": rr,
            "space_ok": False,
            "rr_ok": False,
            "level": "insufficient",
            "message": errors[0],
            "error": errors[0],
            "errors": errors,
        }

    assert rr is not None

    space_ok = space >= MIN_PROFIT_SPACE
    rr_ok = rr >= MIN_RR
    level = profit_space_level(space)

    messages = []
    if not space_ok:
        messages.append(
            f"利润空间 {space:,.0f} 美元，低于最低要求 {MIN_PROFIT_SPACE:,.0f} 美元。"
        )
    elif level == "best":
        messages.append("利润空间优秀。")
    elif level == "good":
        messages.append("利润空间良好。")
    else:
        messages.append("利润空间达到基础要求。")

    if not rr_ok:
        messages.append(
            f"盈亏比 {rr:.2f}，低于最低要求 {MIN_RR:.2f}。"
        )
    else:
        messages.append("盈亏比达标。")

    all_ok = space_ok and rr_ok
    message = "".join(messages) if not all_ok else "利润空间与盈亏比均达标。"

    # ok=True 表示「算成功」；是否达到研究门槛看 space_ok / rr_ok
    return {
        "ok": True,
        "current_price": current,
        "target_price": target,
        "stop_loss": risk,
        "profit_space": space,
        "risk": risk,
        "rr": round(rr, 4),
        "space_ok": space_ok,
        "rr_ok": rr_ok,
        "level": level,
        "message": message,
        "error": "" if all_ok else message,
        "errors": [] if all_ok else messages,
        "meets_research_threshold": all_ok,
        "min_profit_space": MIN_PROFIT_SPACE,
        "min_rr": MIN_RR,
    }


def format_rr(rr: Any) -> str:
    try:
        value = float(rr)
    except (TypeError, ValueError):
        return "--"
    if value <= 0:
        return "--"
    return f"{value:.2f}"


if __name__ == "__main__":
    from pprint import pprint

    print("=== 达标示例 ===")
    pprint(calc_profit_rr(64000, 70000, 2000))

    print("\n=== 利润不足 ===")
    pprint(calc_profit_rr(64000, 65000, 2000))

    print("\n=== 盈亏比不足 ===")
    pprint(calc_profit_rr(64000, 70000, 5000))

    print("\n=== 价格相同 ===")
    pprint(calc_profit_rr(64000, 64000, 2000))