"""
Hunter-OS 研究记录（CSV）

统一数据入口：
- 路径：项目根目录 / data / analysis.csv
- 其他页面请只用本模块的 load / save / backup / delete
- 不构成投资建议，仅供研究记录
"""

from __future__ import annotations

import csv
import shutil
import sys
from pathlib import Path
from typing import Any

import pandas as pd

# 允许：python modules\database.py
_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

# ---------- 路径 ----------
PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
FILE_PATH = DATA_DIR / "analysis.csv"
BACKUP_DIR = DATA_DIR / "backups"

# ---------- 表结构 ----------
HEADER = [
    "date",
    "trend",
    "days",
    "location",
    "current_price",
    "target_price",
    "profit_space",
    "stop_loss",
    "rr",
]

NUMERIC_COLUMNS = [
    "days",
    "current_price",
    "target_price",
    "profit_space",
    "stop_loss",
    "rr",
]

# 兼容中文列名（History 导出或手工改表时）
COLUMN_ALIASES = {
    "date": ["date", "日期", "时间"],
    "trend": ["trend", "市场阶段", "阶段"],
    "days": ["days", "震荡天数", "天数"],
    "location": ["location", "关键位置/理由", "关键位置", "理由"],
    "current_price": ["current_price", "当前价格"],
    "target_price": ["target_price", "目标价格"],
    "profit_space": ["profit_space", "盈利空间", "利润空间"],
    "stop_loss": ["stop_loss", "止损空间", "止损金额"],
    "rr": ["rr", "盈亏比", "RR"],
}


# =========================
# 基础工具
# =========================

def ensure_data_dir() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)


def empty_frame() -> pd.DataFrame:
    return pd.DataFrame(columns=HEADER)


def convert_to_float(value: Any, field_name: str) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        raise ValueError(f"{field_name}必须是数字。")


def _normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """把各种列名统一成 HEADER；缺的列补 None。"""
    if df is None or df.empty:
        return empty_frame()

    df = df.copy()
    df.columns = [str(c).strip() for c in df.columns]
    lower_map = {str(c).strip().lower(): c for c in df.columns}

    out = pd.DataFrame()
    for standard, aliases in COLUMN_ALIASES.items():
        found = None
        for alias in aliases:
            if alias in df.columns:
                found = alias
                break
            key = alias.lower()
            if key in lower_map:
                found = lower_map[key]
                break
        out[standard] = df[found] if found is not None else None

    return out[HEADER]


def _parse_dates(series: pd.Series) -> pd.Series:
    """解析日期；失败为 NaT，不造假日期。"""
    if series is None:
        return pd.Series(dtype="datetime64[ns]")

    try:
        parsed = pd.to_datetime(series, errors="coerce", format="mixed")
    except (TypeError, ValueError):
        parsed = pd.to_datetime(series, errors="coerce")

    # 仍失败的再试几种常见格式
    if parsed.isna().any():
        formats = [
            "%Y-%m-%d %H:%M:%S",
            "%Y/%m/%d %H:%M:%S",
            "%Y-%m-%d %H:%M",
            "%Y/%m/%d %H:%M",
            "%Y-%m-%d",
            "%Y/%m/%d",
        ]
        bad_index = parsed[parsed.isna()].index
        for fmt in formats:
            if len(bad_index) == 0:
                break
            trial = pd.to_datetime(series.loc[bad_index], errors="coerce", format=fmt)
            ok = trial.notna()
            if ok.any():
                parsed.loc[trial.index[ok]] = trial.loc[ok]
                bad_index = parsed[parsed.isna()].index

    return parsed


def _is_valid_record_row(row: pd.Series) -> bool:
    """过滤明显坏行（截断、空字段、非法数字）。"""
    if pd.isna(row.get("date")):
        return False

    trend = row.get("trend")
    location = row.get("location")
    if trend is None or (isinstance(trend, float) and pd.isna(trend)):
        return False
    if location is None or (isinstance(location, float) and pd.isna(location)):
        return False
    if not str(trend).strip() or not str(location).strip():
        return False

    for col in NUMERIC_COLUMNS:
        val = row.get(col)
        if pd.isna(val):
            return False
        try:
            num = float(val)
        except (TypeError, ValueError):
            return False
        if col == "days":
            if num < 0:
                return False
        else:
            if num <= 0:
                return False

    return True


# =========================
# 读取
# =========================

def load_analysis() -> pd.DataFrame:
    """
    读取全部有效研究记录。
    - 日期无效或字段残缺的行会丢弃（不填假日期）
    - 读失败返回空表，不抛到页面
    """
    if not FILE_PATH.exists():
        return empty_frame()

    try:
        if FILE_PATH.stat().st_size == 0:
            return empty_frame()
    except OSError:
        return empty_frame()

    df = None
    for encoding in ("utf-8-sig", "utf-8", "gbk"):
        try:
            df = pd.read_csv(FILE_PATH, encoding=encoding)
            break
        except pd.errors.EmptyDataError:
            return empty_frame()
        except UnicodeDecodeError:
            continue
        except Exception:
            continue

    if df is None or df.empty:
        return empty_frame()

    df = _normalize_columns(df)
    df["date"] = _parse_dates(df["date"])

    for col in NUMERIC_COLUMNS:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # 只保留完整有效行
    mask = df.apply(_is_valid_record_row, axis=1)
    df = df.loc[mask].copy()

    if df.empty:
        return empty_frame()

    df = df.sort_values(by="date").reset_index(drop=True)
    return df[HEADER].copy()


def get_data_info() -> dict[str, Any]:
    """数据文件信息，供页面展示与排错。"""
    exists = FILE_PATH.exists()
    try:
        size = FILE_PATH.stat().st_size if exists else 0
    except OSError:
        size = 0

    df = load_analysis()
    return {
        "path": str(FILE_PATH),
        "exists": exists,
        "size_bytes": size,
        "count": int(len(df)),
        "backup_dir": str(BACKUP_DIR),
    }


# =========================
# 写入
# =========================

def rewrite_dataframe(df: pd.DataFrame) -> None:
    """把 DataFrame 完整写回 CSV（覆盖）。"""
    ensure_data_dir()

    if df is None or df.empty:
        with FILE_PATH.open("w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=HEADER)
            writer.writeheader()
        return

    out = df.copy()
    for col in HEADER:
        if col not in out.columns:
            out[col] = None
    out = out[HEADER].copy()

    out["date"] = pd.to_datetime(out["date"], errors="coerce")
    out = out.dropna(subset=["date"]).copy()
    out["date"] = out["date"].dt.strftime("%Y-%m-%d %H:%M:%S")

    for col in NUMERIC_COLUMNS:
        out[col] = pd.to_numeric(out[col], errors="coerce")

    out.to_csv(FILE_PATH, index=False, encoding="utf-8-sig")


def save_analysis(
    trend: str,
    days: int,
    location: str,
    current_price: float,
    target_price: float,
    profit_space: float,
    stop_loss: float,
    rr: float,
) -> dict[str, Any]:
    """
    追加保存一条研究记录。
    成功返回摘要 dict；失败抛 ValueError。
    """
    if not trend or not str(trend).strip():
        raise ValueError("市场阶段不能为空。")

    if not location or not str(location).strip():
        raise ValueError("关键位置或交易理由不能为空。")

    try:
        days = int(days)
    except (TypeError, ValueError):
        raise ValueError("震荡天数必须是整数。")

    if days < 0:
        raise ValueError("震荡天数不能小于0。")

    current_price = convert_to_float(current_price, "当前价格")
    target_price = convert_to_float(target_price, "目标价格")
    profit_space = convert_to_float(profit_space, "盈利空间")
    stop_loss = convert_to_float(stop_loss, "止损空间")
    rr = convert_to_float(rr, "盈亏比")

    if current_price <= 0:
        raise ValueError("当前价格必须大于0。")
    if target_price <= 0:
        raise ValueError("目标价格必须大于0。")
    if profit_space <= 0:
        raise ValueError("盈利空间必须大于0。")
    if stop_loss <= 0:
        raise ValueError("止损空间必须大于0。")
    if rr <= 0:
        raise ValueError("盈亏比必须大于0。")

    ensure_data_dir()

    file_exists = FILE_PATH.exists() and FILE_PATH.stat().st_size > 0

    record = {
        "date": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M:%S"),
        "trend": str(trend).strip(),
        "days": days,
        "location": str(location).strip(),
        "current_price": current_price,
        "target_price": target_price,
        "profit_space": profit_space,
        "stop_loss": stop_loss,
        "rr": round(float(rr), 2),
    }

    # 每次完整写一行，避免粘行
    with FILE_PATH.open(mode="a", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=HEADER, lineterminator="\n")
        if not file_exists:
            writer.writeheader()
        writer.writerow(record)
        f.flush()

    return {
        "ok": True,
        "record": record,
        "path": str(FILE_PATH),
        "count_after": get_data_info()["count"],
    }


# =========================
# 备份 / 删除
# =========================

def backup_analysis() -> dict[str, Any]:
    """备份当前 CSV 到 data/backups/。"""
    ensure_data_dir()
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)

    if not FILE_PATH.exists() or FILE_PATH.stat().st_size == 0:
        return {
            "ok": False,
            "message": "没有可备份的研究记录文件。",
            "path": "",
        }

    # 若有效记录为 0，仍允许备份原始文件（便于排错）
    stamp = pd.Timestamp.now().strftime("%Y%m%d_%H%M%S")
    target = BACKUP_DIR / f"analysis_{stamp}.csv"
    shutil.copy2(FILE_PATH, target)

    return {
        "ok": True,
        "message": "备份成功。",
        "path": str(target),
    }


def delete_last_analysis() -> dict[str, Any]:
    """
    删除最后一条有效记录。
    删除前自动备份。
    """
    df = load_analysis()
    if df.empty:
        return {
            "ok": False,
            "message": "没有可删除的记录。",
            "deleted": None,
        }

    backup_result = backup_analysis()
    deleted_row = df.iloc[-1].to_dict()
    new_df = df.iloc[:-1].copy()

    rewrite_dataframe(new_df)

    return {
        "ok": True,
        "message": "已删除最后一条记录。",
        "deleted": {
            "date": str(deleted_row.get("date")),
            "trend": deleted_row.get("trend"),
            "location": deleted_row.get("location"),
            "rr": deleted_row.get("rr"),
        },
        "backup": backup_result,
        "count_after": int(len(new_df)),
    }


# =========================
# 本地测试
# =========================

if __name__ == "__main__":
    from pprint import pprint

    print("FILE:", FILE_PATH)
    print("exists:", FILE_PATH.exists())
    if FILE_PATH.exists():
        raw = FILE_PATH.read_text(encoding="utf-8-sig", errors="replace")
        print("---- raw head ----")
        print(raw[:500])
        print("------------------")

    info = get_data_info()
    pprint(info)

    df = load_analysis()
    print("rows:", len(df))
    if len(df):
        print(df[["date", "trend", "days", "rr"]].tail(5).to_string(index=False))
    else:
        print("EMPTY (no valid rows)")