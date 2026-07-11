"""
Hunter Decision 页面
与 app 首页统一：利润/盈亏比走 modules.profit.calc_profit_rr
"""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from modules.dashboard import get_dashboard_data
from modules.database import save_analysis
from modules.decision_engine import analyze, suggest_form_trend
from modules.profit import calc_profit_rr
from modules.rules import (
    BEST_PROFIT_SPACE,
    GOOD_PROFIT_SPACE,
    MIN_CONSOLIDATION_DAYS,
    MIN_PROFIT_SPACE,
)

FULL_CONSOLIDATION_DAYS = 7
FORM_TREND_OPTIONS = ["大涨结束", "大跌结束", "都不是"]

st.set_page_config(
    page_title="Hunter Decision",
    page_icon="🎯",
    layout="wide",
)

st.title("🎯 Hunter Decision Engine")
st.subheader("BTC 交易研究计划")
st.caption("只做研究与记录，不会自动下单，不构成投资建议。")
st.info("宁可错过，不可做错。")
st.divider()


# ---------- 行情建议（D1+，与首页一致）----------
try:
    dash = get_dashboard_data()
    if not isinstance(dash, dict):
        dash = {}
except Exception:
    dash = {}

market_status = dash.get("status") or "未知"
suggested_trend = suggest_form_trend(market_status)
btc_price = dash.get("price")
try:
    default_price = float(btc_price) if btc_price is not None else 100000.0
    if default_price <= 0:
        default_price = 100000.0
except (TypeError, ValueError):
    default_price = 100000.0

st.caption(f"系统行情状态：{market_status}　｜　建议研究阶段：{suggested_trend}")
st.caption("「建议研究阶段」给 Step1 作参考，不是 Hunter 评分等级（A+/B/C/D）。")

try:
    default_trend_index = FORM_TREND_OPTIONS.index(suggested_trend)
except ValueError:
    default_trend_index = 2


# ==========================
# Step 1：市场环境
# ==========================
st.header("Step 1：市场环境")

trend = st.radio(
    "当前市场属于：",
    FORM_TREND_OPTIONS,
    index=default_trend_index,
    horizontal=True,
    help="默认按系统行情建议，可手改。",
)

if trend == "都不是":
    st.warning("当前选择为「都不是」：按规则暂不满足研究环境，可继续填写仅作记录。")
else:
    st.success(f"已选择：{trend}")


# ==========================
# Step 2：震荡确认
# ==========================
st.header("Step 2：震荡确认")

days = st.number_input(
    "震荡天数",
    min_value=0,
    max_value=100,
    value=int(MIN_CONSOLIDATION_DAYS),
    step=1,
)

if days < MIN_CONSOLIDATION_DAYS:
    st.warning(
        f"震荡时间不足：当前 {days} 天，至少需要 {MIN_CONSOLIDATION_DAYS} 天。"
    )
elif days < FULL_CONSOLIDATION_DAYS:
    st.info("已达最低震荡天数，但时间仍不算充分。")
else:
    st.success("震荡时间较充分。")


# ==========================
# Step 3：关键位置
# ==========================
st.header("Step 3：关键位置")

location = st.radio(
    "当前位置是否已经来到：",
    [
        "上一轮暴跌形成的重要支撑",
        "上一轮暴涨形成的重要阻力",
        "都不是",
    ],
    horizontal=True,
)

if location == "都不是":
    st.warning("当前不在关键支撑/阻力，决策引擎通常不会通过。")
else:
    st.success(f"已选择：{location}")


# ==========================
# Step 4：利润空间 + 止损（统一计算）
# ==========================
st.header("Step 4：利润空间与止损")

st.caption(
    "利润空间 = |目标价 − 当前价|；"
    "止损空间是愿意亏的美元金额（不是止损价）；"
    "盈亏比 = 利润空间 ÷ 止损空间。"
)

price_col1, price_col2 = st.columns(2)
with price_col1:
    current_price = st.number_input(
        "当前价格",
        min_value=0.0,
        value=float(default_price),
        step=100.0,
        format="%.2f",
    )
with price_col2:
    target_price = st.number_input(
        "目标价格",
        min_value=0.0,
        value=float(default_price),
        step=100.0,
        format="%.2f",
    )

stop_loss = st.number_input(
    "止损空间（USD，不是止损价）",
    min_value=0.0,
    value=2500.0,
    step=100.0,
    format="%.2f",
    help="盈亏比 = 利润空间 ÷ 止损空间；与首页「新建研究」相同。",
)

calc = calc_profit_rr(
    current_price=current_price,
    target_price=target_price,
    stop_loss=stop_loss,
)

if not calc["ok"]:
    space = 0.0
    rr = 0.0
    for msg in calc.get("errors") or [calc.get("message") or "计算失败"]:
        st.error(msg)
else:
    space = float(calc["profit_space"])
    rr = float(calc["rr"])

    m1, m2, m3 = st.columns(3)
    with m1:
        st.metric("利润空间（USD）", f"{space:,.0f}")
    with m2:
        st.metric("盈亏比 RR", f"{rr:.2f}")
    with m3:
        level_map = {
            "insufficient": "不足",
            "base": "基础达标",
            "good": "良好",
            "best": "优秀",
        }
        st.metric(
            "利润等级",
            level_map.get(calc.get("level"), calc.get("level", "--")),
        )

    # 利润空间提示（与 rules 一致）
    if not calc["space_ok"]:
        st.warning(
            f"利润空间不足最低要求 {MIN_PROFIT_SPACE:,.0f} 美元。"
        )
    elif space < GOOD_PROFIT_SPACE:
        st.info("已达最低利润标准，空间一般。")
    elif space < BEST_PROFIT_SPACE:
        st.success("交易空间较好。")
    else:
        st.success("交易空间优秀。")

    # 盈亏比提示
    if not calc["rr_ok"]:
        st.warning(
            f"盈亏比 {rr:.2f}，低于最低要求 {calc.get('min_rr', 2.0):.2f}，暂不建议当作合格计划。"
        )
    else:
        st.success("盈亏比达到研究门槛。")

    st.caption(calc.get("message", ""))


# ==========================
# 决策引擎
# ==========================
result = analyze(
    trend=trend,
    days=days,
    location=location,
    space=space,
    rr=rr,
)

required_keys = {"pass", "step", "title", "result", "reason", "next"}
if not isinstance(result, dict):
    st.error("决策引擎返回的数据格式错误。")
    st.stop()

missing = required_keys - set(result.keys())
if missing:
    st.error("决策引擎返回结果缺少字段：" + ", ".join(sorted(missing)))
    st.stop()

st.divider()
st.subheader("🧠 Hunter Decision")

if result["pass"]:
    st.success(result["result"])
else:
    st.warning(result["result"])

st.write(f"当前停止位置：Step {result['step']}｜{result['title']}")
st.write(f"原因：{result['reason']}")
st.info(f"下一步建议：{result['next']}")


# ==========================
# 保存
# ==========================
st.divider()
st.subheader("💾 保存本次研究")

# 与首页一致：基础字段合法即可点保存；利润/RR 不达标时在按钮逻辑里拦截（更清晰）
can_click = (
    trend != "都不是"
    and location != "都不是"
    and days >= 0
    and current_price > 0
    and target_price > 0
    and calc.get("ok") is True
    and space > 0
    and stop_loss > 0
    and rr > 0
)

if not result["pass"]:
    st.caption("决策引擎未全部通过：仍可保存，用于记录这次被拒绝/待观察的研究。")

if not calc.get("space_ok") or not calc.get("rr_ok"):
    st.caption(
        "若利润空间或盈亏比未达门槛，点击保存时会提示失败"
        "（与首页「新建研究」硬门槛一致）。"
    )

if st.button("✅ 保存本次分析", type="primary", disabled=not can_click):
    # 与 app 一致：利润与 RR 必须达标才写入
    if not calc.get("ok"):
        st.error(calc.get("message") or "计算失败，无法保存。")
    elif not calc.get("space_ok"):
        st.error(
            f"利润空间不足，最低要求 {MIN_PROFIT_SPACE:,.0f} 美元，当前约 {space:,.0f}。"
        )
    elif not calc.get("rr_ok"):
        st.error(
            f"盈亏比不足，最低要求 {calc.get('min_rr', 2.0):.2f}，当前 {rr:.2f}。"
        )
    else:
        try:
            saved = save_analysis(
                trend=trend,
                days=int(days),
                location=location,
                current_price=current_price,
                target_price=target_price,
                profit_space=space,
                stop_loss=stop_loss,
                rr=rr,
            )
            st.success(
                f"分析记录已保存：利润空间 {space:,.0f} USD，盈亏比 {rr:.2f}。"
            )
            st.caption(
                f"当前共 {saved.get('count_after', '?')} 条｜"
                f"决策：{result.get('result', '')}"
            )
        except ValueError as error:
            st.error(f"保存失败：{error}")
        except Exception as error:
            st.error("保存失败，请把下面的错误信息发给我：" + str(error))

st.divider()
st.caption("Hunter Decision ｜ 计算模块：modules.profit ｜ 规则：modules.rules")