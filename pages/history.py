"""
Hunter Analysis History
统一使用 modules.database，与首页同一数据源。
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from modules.database import get_data_info, load_analysis

st.set_page_config(
    page_title="Analysis History",
    page_icon="📊",
    layout="wide",
)

st.title("📊 Hunter Analysis History")

info = get_data_info()
df = load_analysis()

st.caption(f"数据文件：{info.get('path')}")
st.caption(f"记录数：{info.get('count', 0)}")

if df is None or df.empty:
    st.info("暂无研究记录。请先在 app 或 decision 页面保存分析。")
    st.stop()

# 展示用副本
show = df.copy()
show["date"] = pd.to_datetime(show["date"], errors="coerce").dt.strftime(
    "%Y-%m-%d %H:%M:%S"
)

st.subheader("最近分析")
st.dataframe(
    show.sort_values(by="date", ascending=False),
    use_container_width=True,
    hide_index=True,
)

st.divider()
st.metric("总分析次数", len(df))

st.divider()
st.subheader("利润空间统计")

profit = pd.to_numeric(df["profit_space"], errors="coerce").dropna()
if profit.empty:
    st.metric("平均利润空间", "--")
else:
    st.metric("平均利润空间", f"{profit.mean():,.0f} USD")

rr = pd.to_numeric(df["rr"], errors="coerce").dropna()
if not rr.empty:
    st.metric("平均盈亏比", f"{rr.mean():.2f}")