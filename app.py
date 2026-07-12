import streamlit as st
import pandas as pd
from datetime import datetime
from streamlit_autorefresh import st_autorefresh
from modules.rules import MIN_CONSOLIDATION_DAYS
from modules.market import get_btc_price
from modules.advice import get_advice
from modules.dashboard import get_dashboard_data

from modules.database import (
    load_analysis,
    save_analysis,
    backup_analysis,
    delete_last_analysis,
)

from modules.decision_engine import (
    analyze,
    suggest_form_trend,
)

from modules.market_data import get_klines

from modules.profit import (
    calc_profit_rr,
    
)

from modules.score import (
    calculate_score,
    get_score_level,
)
st.set_page_config(
    page_title="Hunter OS",
    page_icon="🎯",
    layout="wide",
)
# 每10秒刷新一次页面，更新价格和K线
st_autorefresh(
    interval=10_000,
    key="market_auto_refresh",
)

VERSION = "0.2.6"
FORM_TREND_OPTIONS = ["大涨结束", "大跌结束", "都不是"]


def safe_float(value, default=0.0):
    try:
        if value is None:
            return default
        if pd.isna(value):
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def format_btc_price(value):
    number = safe_float(value)
    if number <= 0:
        return "--"
    return f"${number:,.0f}"


def format_change(value):
    try:
        if value is None or pd.isna(value):
            return "--"
        return f"{float(value):.2f}%"
    except (TypeError, ValueError):
        return "--"


def load_market_dashboard():
    try:
        data = get_dashboard_data()
        if not isinstance(data, dict):
            return {"_error": "行情模块返回的数据不是字典。"}
        return data
    except Exception as error:
        return {"_error": str(error)}


def get_latest_date_text(latest):
    if latest is None:
        return ""
    try:
        latest_date = pd.to_datetime(latest.get("date"), errors="coerce")
        if pd.isna(latest_date):
            return ""
        return latest_date.strftime("%Y-%m-%d %H:%M")
    except Exception:
        return ""


def trend_option_index(suggested: str) -> int:
    try:
        return FORM_TREND_OPTIONS.index(suggested)
    except ValueError:
        return FORM_TREND_OPTIONS.index("都不是")


def get_data_info(dataframe):
    """
    汇总交易研究数据。

    如果没有记录，也返回完整的默认数据，
    防止首页因为空数据报错。
    """

    default_info = {
        "record_count": 0,
        "recent_count": 0,
        "average_rr": 0.0,
        "latest_price": 0.0,
        "latest_rr": 0.0,
        "latest_trend": "暂无数据",
        "latest_date": None,
        "has_data": False,
    }

    if not isinstance(dataframe, pd.DataFrame):
        return default_info

    if dataframe.empty:
        return default_info

    result = default_info.copy()

    result["has_data"] = True
    result["record_count"] = len(dataframe)

    # 日期处理
    if "date" in dataframe.columns:

        date_series = pd.to_datetime(
            dataframe["date"],
            errors="coerce",
        )

        valid_dates = date_series.dropna()

        if not valid_dates.empty:
            result["latest_date"] = valid_dates.iloc[-1]

            ninety_days_ago = (
                pd.Timestamp.now()
                - pd.Timedelta(days=90)
            )

            result["recent_count"] = int(
                (valid_dates >= ninety_days_ago).sum()
            )

    # 盈亏比处理
    if "rr" in dataframe.columns:

        rr_series = pd.to_numeric(
            dataframe["rr"],
            errors="coerce",
        ).dropna()

        if not rr_series.empty:
            result["average_rr"] = float(
                rr_series.mean()
            )

            result["latest_rr"] = float(
                rr_series.iloc[-1]
            )

    # 最新记录
    latest = dataframe.iloc[-1]

    if "current_price" in dataframe.columns:
        result["latest_price"] = safe_float(
            latest.get("current_price")
        )

    if "trend" in dataframe.columns:
        result["latest_trend"] = str(
            latest.get("trend", "暂无数据")
        )

    return result


if "show_analysis_form" not in st.session_state:
    st.session_state.show_analysis_form = False


# ---------- 数据 ----------
df = load_analysis()
if not isinstance(df, pd.DataFrame):
    df = pd.DataFrame()

data_info = get_data_info(df)
if not df.empty:
    latest = df.iloc[-1]
    latest_price = safe_float(latest.get("current_price"))
    latest_rr = safe_float(latest.get("rr"))
    latest_trend = str(latest.get("trend", "暂无数据"))
else:
    latest = None
    latest_price = 0.0
    latest_rr = 0.0
    latest_trend = "暂无数据"

dashboard = load_market_dashboard()
dashboard_error = dashboard.get("_error")

btc_price = safe_float(dashboard.get("price"))
if btc_price <= 0:
    btc_price = latest_price

change_24h = dashboard.get("24h")
change_7d = dashboard.get("7d")
change_30d = dashboard.get("30d")

market_status = dashboard.get("status") or "等待分析"
suggested_trend = suggest_form_trend(market_status)


# ---------- 标题 ----------
st.title("🎯 Hunter OS")
st.subheader("BTC 交易研究系统")
st.caption(
    "用来记录和研究 BTC 交易计划。"
    "系统不会自动下单，输出不构成投资建议。"
)
st.divider()


# ---------- 顶部概览 ----------
now = pd.Timestamp.now()
ninety_days_ago = now - pd.Timedelta(days=90)

if not df.empty:
    date_series = pd.to_datetime(df["date"], errors="coerce")
    recent_df = df[date_series >= ninety_days_ago]
    recent_count = len(recent_df)
    average_rr = pd.to_numeric(recent_df["rr"], errors="coerce").dropna().mean()
    average_rr_text = "--" if pd.isna(average_rr) else f"{average_rr:.2f}"
else:
    recent_count = 0
    average_rr_text = "--"

c1, c2, c3, c4 = st.columns(4)

with c1:
    st.metric("₿ BTC", format_btc_price(btc_price))
    st.caption(f"24H {format_change(change_24h)}　·　7D {format_change(change_7d)}　·　30D {format_change(change_30d)}")
    if dashboard_error:
        st.caption("行情暂时不可用，已尝试用最近研究价格代替。")

with c2:
    st.metric("近 90 天研究", f"{recent_count} 笔")

with c3:
    st.metric("近 90 天平均盈亏比", average_rr_text)

with c4:
    st.metric("全部记录", f"{data_info.get('count', 0)} 笔")

st.info("原则：宁可错过，不可做错。")

i1, i2, i3 = st.columns(3)
with i1:
    st.info("📅 " + datetime.now().strftime("%Y-%m-%d"))
with i2:
    st.info(f"📦 版本 {VERSION}")
with i3:
    if dashboard_error:
        st.warning("🟡 行情等待连接")
    else:
        st.success("🟢 系统运行正常")


# ---------- 人工周期（评分用）----------
st.divider()
st.subheader("🧭 多周期观察（手动）")
st.caption(
    "周线 / 日线 / 4 小时由你观察后选择，用于计算 **Hunter 评分等级（A+/B/C/D）**。"
    "这和下面的「建议研究阶段」不是同一件事。"
)

mc1, mc2, mc3 = st.columns(3)
with mc1:
    weekly = st.selectbox("周线", ["上涨", "横盘", "下跌"], index=0)
with mc2:
    daily = st.selectbox("日线", ["突破", "上涨", "横盘", "下跌"], index=2)
with mc3:
    four_hour = st.selectbox(
        "4 小时",
        ["确认", "上涨", "等待确认", "横盘", "下跌"],
        index=2,
    )

sc1, sc2 = st.columns(2)
with sc1:
    st.caption(f"系统行情状态（自动）：**{market_status}**")
with sc2:
    st.caption(f"建议研究阶段（给新建表单）：**{suggested_trend}**")

if suggested_trend == "都不是":
    st.caption("说明：当前自动行情未到「大涨/大跌后的震荡」，系统建议先等待；你仍可手改后记录。")
else:
    st.caption("说明：系统认为较接近可研究的结束段，新建分析时会默认勾选该阶段。")


# ---------- 评分 ----------
hunter_score = calculate_score(
    weekly=weekly,
    daily=daily,
    four_hour=four_hour,
    rr=latest_rr if latest_rr > 0 else None,
)
score_level = get_score_level(hunter_score)
advice = get_advice(score_level)


# ---------- Dashboard ----------
st.divider()
st.subheader("📊 研究看板")

d1, d2, d3 = st.columns(3)

with d1:
    st.metric("最近一条市场阶段", latest_trend)
    latest_date_text = get_latest_date_text(latest)
    st.write("最新记录时间：" + (latest_date_text or "暂无"))

with d2:
    st.metric("Hunter 评分", hunter_score)
    st.write(f"**评分等级：{score_level}**（由周/日/4H 等研究条件计算）")
    st.write(advice)
    st.write("当前手动周期：")
    st.write(f"· 周线 {weekly}　· 日线 {daily}　· 4H {four_hour}")

    reasons = dashboard.get("hunter_reasons", [])
    if isinstance(reasons, str):
        reasons = [reasons]
    if reasons:
        st.write("行情侧补充：")
        for reason in reasons:
            st.write("•", reason)

with d3:
    st.metric("研究建议摘要", advice)
    st.caption(f"自动行情：{market_status}")
    st.caption(f"建议阶段：{suggested_trend}")
    st.caption("评分等级 ≠ 建议研究阶段")


# ---------- 风险条 ----------
st.divider()
st.subheader("⚠️ 研究完整度（按评分）")
if hunter_score >= 80:
    st.success("🟢 条件较完整，可准备更细的计划（仍须过利润与盈亏比门槛）。")
elif hunter_score >= 60:
    st.warning("🟡 条件一般，建议继续观察确认。")
else:
    st.error("🔴 条件不足，优先等待，不必强行开研究。")

st.subheader("📈 你选择的周期")
k1, k2, k3 = st.columns(3)
with k1:
    st.metric("周线", weekly)
with k2:
    st.metric("日线", daily)
with k3:
    st.metric("4 小时", four_hour)


# ---------- 新建研究 ----------
st.divider()
st.subheader("📝 新建交易研究")
st.caption(
    "保存前会检查：市场阶段、震荡天数、关键位置、"
    f"利润空间（≥ 规则最低）、盈亏比（≥ 2）。"
    "计算与 Decision 页相同（modules.profit）。"
)

if st.button("🚀 开始新分析", type="primary"):
    st.session_state.show_analysis_form = True

if st.session_state.show_analysis_form:
    if suggested_trend == "都不是":
        st.warning(
            f"自动行情为「{market_status}」，建议研究阶段：都不是。可手改，但引擎可能不通过。"
        )
    else:
        st.success(
            f"自动行情为「{market_status}」，建议研究阶段：{suggested_trend}（可手改）。"
        )

    app.py = btc_price if btc_price > 0 else 0.0
    default_trend_index = trend_option_index(suggested_trend)

    with st.form("analysis_form"):
        submitted = st.form_submit_button("开始分析")
        trend = st.radio(
            "Step 1：市场阶段",
            FORM_TREND_OPTIONS,
            index=default_trend_index,
            horizontal=True,
            help="对应 Decision 页 Step1；默认来自系统建议。",
        )
        days = st.number_input(
            "Step 2：震荡天数",
            min_value=0,
            value=int(MIN_CONSOLIDATION_DAYS),
            step=1,
        )
        location = st.text_input(
            "Step 3：关键位置或交易理由",
            placeholder="例如：上一轮暴跌形成的重要支撑",
        )

        p1, p2 = st.columns(2)
        with p1:
            btc_price = get_btc_price()
            
            current_price = st.number_input(
                "当前价格",
                min_value=0.0,
                value=float(default_price),
                step=100.0,
            )
        with p2:
            target_price = st.number_input(
                "目标价格",
                min_value=0.0,
                value=float(default_price),
                step=100.0,
            )

        stop_loss = st.number_input(
            
            "止损空间（USD，不是止损价）",
            min_value=0.0,
            value=2500.0,
            step=100.0,
            help="盈亏比 = |目标−当前| ÷ 止损空间",
        )
        
        submitted = st.form_submit_button("保存研究计划", type="primary")
        if current_price > 0 and target_price > 0 and stop_loss > 0:
            profit_space = abs(target_price - current_price)
            rr = round(profit_space / stop_loss, 2)
        else:
            profit_space = 0
            rr = 0
    if submitted:
        errors = []

        if trend == "都不是":
            errors.append("市场阶段为「都不是」，不符合保存条件。")
        if days < MIN_CONSOLIDATION_DAYS:
            errors.append(f"震荡天数不能少于 {MIN_CONSOLIDATION_DAYS} 天。")
        if not str(location).strip():
            errors.append("关键位置或交易理由不能为空。")

        calc = calc_profit_rr(
            current_price=current_price,
            target_price=target_price,
            stop_loss=stop_loss,
        )

        if not calc["ok"]:
            for msg in calc.get("errors") or [calc.get("message") or "计算失败"]:
                if msg and msg not in errors:
                    errors.append(msg)
        else:
            if not calc["space_ok"]:
                for msg in calc.get("errors", []):
                    if "利润" in msg and msg not in errors:
                        errors.append(msg)
                if not any("利润" in e for e in errors):
                    errors.append(calc.get("message") or "利润空间不足。")
            if not calc["rr_ok"]:
                for msg in calc.get("errors", []):
                    if "盈亏比" in msg and msg not in errors:
                        errors.append(msg)
                if not any("盈亏比" in e for e in errors):
                    errors.append(
                        f"盈亏比不足，最低要求 {calc.get('min_rr', 2.0):.2f}。"
                    )

        if errors:
            for error in errors:
                st.error(error)
            if calc.get("profit_space") is not None:
                rr_show = calc.get("rr")
                rr_text = f"{rr_show:.2f}" if rr_show is not None else "--"
                st.info(
                    f"试算：利润空间 {calc['profit_space']:,.0f} USD，"
                    f"盈亏比 {rr_text}。{calc.get('message', '')}"
                )
        else:
            profit_space = calc["profit_space"]
            rr = calc["rr"]
            decision = analyze(
                trend=trend,
                days=days,
                location=location,
                space=profit_space,
                rr=rr,
            )
            if not decision.get("pass"):
                st.warning(
                    f"决策引擎：{decision.get('result', '')} — {decision.get('reason', '')}"
                )
                st.caption(f"下一步：{decision.get('next', '')}")

            try:
                saved = save_analysis(
                    trend=trend,
                    days=int(days),
                    location=location,
                    current_price=current_price,
                    target_price=target_price,
                    profit_space=profit_space,
                    stop_loss=stop_loss,
                    rr=rr,
                )
                st.success(
                    f"已保存：利润 {profit_space:,.0f} USD，"
                    f"盈亏比 {rr:.2f}（{calc.get('level', '--')}）"
                )
                st.caption(
                    f"引擎：{decision.get('result', '')}　｜　"
                    f"总记录 {saved.get('count_after', '?')} 条"
                )
                st.session_state.show_analysis_form = False
                st.rerun()
            except ValueError as error:
                st.error(str(error))
            except Exception as error:
                st.error("保存失败，请把错误发给我：" + str(error))


# ---------- 历史 ----------
# =========================
# BTC K线图
# =========================

st.divider()

st.subheader("📈 BTC/USDT K线")

st.caption(
    "K线来自 Binance 公共行情接口，仅用于研究，不会自动下单。"
)

kline_col1, kline_col2 = st.columns(2)


with kline_col1:
    kline_interval = st.selectbox(
        "K线周期",
        [
            "1m",
            "5m",
            "15m",
            "1h",
            "4h",
            "1d",
        ],
        index=3,
        key="kline_interval",
    )


with kline_col2:
    kline_limit = st.selectbox(
        "显示K线数量",
        [
            50,
            100,
            200,
            300,
        ],
        index=1,
        key="kline_limit",
    )


try:

    kline_df = get_klines(
        interval=kline_interval,
        limit=kline_limit,
    )

    if kline_df.empty:

        st.info(
            "暂时没有K线数据。"
        )

    else:

        figure = go.Figure(
            data=[
                go.Candlestick(
                    x=kline_df["open_time"],
                    open=kline_df["open"],
                    high=kline_df["high"],
                    low=kline_df["low"],
                    close=kline_df["close"],
                    increasing_line_color="#26a69a",
                    decreasing_line_color="#ef5350",
                    name="BTC/USDT",
                )
            ]
        )

        figure.update_layout(
            height=520,
            margin=dict(
                l=10,
                r=10,
                t=30,
                b=10,
            ),
            xaxis_title="时间",
            yaxis_title="价格（USDT）",
            xaxis_rangeslider_visible=False,
            template="plotly_dark",
        )

        st.plotly_chart(
            figure,
            use_container_width=True,
        )

except Exception as error:

    st.error(
        "K线数据加载失败："
        + str(error)
    )

    st.info(
        "如果持续失败，可能是当前网络无法访问 Binance 公共接口。"
    )
st.subheader("🗂 最近研究记录")
st.caption(f"数据文件：`{data_info.get('path', '')}`　｜　共 {data_info.get('count', 0)} 条")
st.caption("与侧边栏 History 页读取同一文件；删除前会自动备份。")

b1, b2, b3 = st.columns(3)
with b1:
    if st.button("💾 备份研究记录"):
        result = backup_analysis()
        if result.get("ok"):
            st.success("备份成功：" + str(result.get("path")))
        else:
            st.warning(result.get("message", "备份失败"))
with b2:
    if st.button("🗑️ 删除最后一条"):
        result = delete_last_analysis()
        if result.get("ok"):
            deleted = result.get("deleted") or {}
            st.success(
                f"已删除：{deleted.get('date', '')}｜"
                f"{deleted.get('trend', '')}｜rr={deleted.get('rr', '')}"
            )
            if result.get("backup", {}).get("ok"):
                st.caption("删除前备份：" + str(result["backup"].get("path")))
            st.rerun()
        else:
            st.warning(result.get("message", "删除失败"))
with b3:
    st.caption("备份目录：data/backups/")

if df.empty:
    st.info("暂无研究记录。可在本页「开始新分析」或 Decision 页保存。")
else:
    display_df = df.tail(10).copy()
    display_df["date"] = pd.to_datetime(
        display_df["date"], errors="coerce"
    ).dt.strftime("%Y-%m-%d %H:%M")

    for column in ["current_price", "target_price", "profit_space", "stop_loss"]:
        display_df[column] = display_df[column].map(
            lambda value: f"{safe_float(value):,.2f}" if safe_float(value) > 0 else "--"
        )
    display_df["rr"] = display_df["rr"].map(
        lambda value: f"{safe_float(value):.2f}" if safe_float(value) > 0 else "--"
    )
    display_df = display_df.rename(
        columns={
            "date": "日期",
            "trend": "市场阶段",
            "days": "震荡天数",
            "location": "关键位置/理由",
            "current_price": "当前价格",
            "target_price": "目标价格",
            "profit_space": "盈利空间",
            "stop_loss": "止损空间",
            "rr": "盈亏比",
        }
    )
    st.dataframe(display_df, use_container_width=True, hide_index=True)

st.divider()
st.caption(f"Hunter OS v{VERSION} ｜ 研究工具，非投资建议")