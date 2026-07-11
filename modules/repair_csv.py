"""
修复粘连/截断的 analysis.csv，并写回干净文件。
用法（在项目根目录）:
    python modules\\repair_csv.py
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pandas as pd

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from modules.database import BACKUP_DIR, FILE_PATH, HEADER, ensure_data_dir

DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}")


def split_glued_text(text: str) -> str:
    """在“数字紧贴日期”处插入换行：2.42026-07-09 → 2.4\\n2026-07-09"""
    # 去掉可能的奇怪空字符
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    # 数字/小数点后直接跟日期 → 换行
    text = re.sub(
        r"([0-9])(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})",
        r"\1\n\2",
        text,
    )
    # 中文或逗号后偶发粘日期（保险）
    text = re.sub(
        r"([^\n])(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})",
        lambda m: m.group(0)
        if m.group(1) == "\n"
        else (m.group(1) + "\n" + m.group(2) if m.group(1) not in "\n" and not m.group(1).isspace()
              and m.group(1) != ","  # 日期不应出现在行中字段中间时...
              else m.group(0)),
        text,
    )
    # 上面第二条可能过激；用更稳的：只在“非换行开头的日期”且前面是数字时已处理
    return text


def repair_text(text: str) -> list[dict]:
    """从可能粘连的文本中抽出记录。"""
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    # 核心修复：小数/数字后紧跟新记录日期
    text = re.sub(
        r"([0-9])(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})",
        r"\1\n\2",
        text,
    )

    lines = [ln.strip() for ln in text.split("\n") if ln.strip()]
    if not lines:
        return []

    # 去掉表头
    if lines[0].lower().startswith("date,"):
        lines = lines[1:]

    records: list[dict] = []
    for line in lines:
        # 一行应类似：date,trend,days,location,price,target,space,stop,rr
        # location 里可能有逗号吗？当前数据基本没有；用 split 最多 9 段
        if not DATE_RE.match(line):
            # 不是以日期开头：可能是残片，跳过
            continue

        parts = line.split(",")
        if len(parts) < 9:
            # 字段不足：截断行，丢弃
            print("SKIP incomplete:", line[:120])
            continue

        # 若 location 等意外含逗号导致 >9，把中间合并回 location
        if len(parts) > 9:
            date = parts[0]
            trend = parts[1]
            days = parts[2]
            rr = parts[-1]
            stop = parts[-2]
            space = parts[-3]
            target = parts[-4]
            current = parts[-5]
            location = ",".join(parts[3:-5])
            parts = [date, trend, days, location, current, target, space, stop, rr]

        date, trend, days, location, current, target, space, stop, rr = parts[:9]

        # 校验日期
        try:
            ts = pd.to_datetime(date, errors="raise")
        except Exception:
            print("SKIP bad date:", date)
            continue

        try:
            rec = {
                "date": ts.strftime("%Y-%m-%d %H:%M:%S"),
                "trend": trend.strip(),
                "days": int(float(days)),
                "location": location.strip(),
                "current_price": float(current),
                "target_price": float(target),
                "profit_space": float(space),
                "stop_loss": float(stop),
                "rr": round(float(rr), 2),
            }
        except Exception as e:
            print("SKIP parse error:", e, "|", line[:120])
            continue

        # 基本合法性
        if rec["current_price"] <= 0 or rec["target_price"] <= 0:
            print("SKIP non-positive price:", rec)
            continue
        if rec["profit_space"] <= 0 or rec["stop_loss"] <= 0 or rec["rr"] <= 0:
            print("SKIP non-positive risk fields:", rec)
            continue

        records.append(rec)

    # 去重（完全相同的行）
    uniq = []
    seen = set()
    for r in records:
        key = tuple(r[h] for h in HEADER)
        if key in seen:
            continue
        seen.add(key)
        uniq.append(r)

    # 按日期排序
    uniq.sort(key=lambda r: r["date"])
    return uniq


def main() -> None:
    ensure_data_dir()
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)

    if not FILE_PATH.exists():
        print("没有找到:", FILE_PATH)
        return

    raw = FILE_PATH.read_text(encoding="utf-8-sig", errors="replace")
    print("==== RAW (first 500) ====")
    print(raw[:500])
    print("====")

    # 再备份一次
    stamp = pd.Timestamp.now().strftime("%Y%m%d_%H%M%S")
    bak = BACKUP_DIR / f"analysis_before_repair_{stamp}.csv"
    bak.write_text(raw, encoding="utf-8-sig")
    print("backup:", bak)

    records = repair_text(raw)
    print("recovered rows:", len(records))
    for r in records:
        print(r)

    df = pd.DataFrame(records, columns=HEADER)
    df.to_csv(FILE_PATH, index=False, encoding="utf-8-sig")
    print("written clean csv ->", FILE_PATH)
    print("done.")


if __name__ == "__main__":
    main()