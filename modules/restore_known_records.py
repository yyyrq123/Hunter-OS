"""从已知完整记录重建 analysis.csv（应急恢复）"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from modules.database import BACKUP_DIR, FILE_PATH, HEADER, ensure_data_dir

RECORDS = [
    {
        "date": "2026-07-09 19:34:05",
        "trend": "大涨结束",
        "days": 3,
        "location": "上一轮暴跌形成的重要支撑",
        "current_price": 100000.0,
        "target_price": 106000.0,
        "profit_space": 6000.0,
        "stop_loss": 2500.0,
        "rr": 2.4,
    },
    {
        "date": "2026-07-09 20:42:08",
        "trend": "大跌结束",
        "days": 9,
        "location": "上一轮暴跌形成的重要支撑",
        "current_price": 62907.0,
        "target_price": 52500.0,
        "profit_space": 10407.0,
        "stop_loss": 2500.0,
        "rr": 4.16,
    },
    {
        "date": "2026-07-10 17:33:27",
        "trend": "大跌结束",
        "days": 10,
        "location": "上一轮的高点",
        "current_price": 64425.6,
        "target_price": 59913.0,
        "profit_space": 4512.6,
        "stop_loss": 2500.0,
        "rr": 1.81,
    },
    {
        "date": "2026-07-10 17:50:20",
        "trend": "大涨结束",
        "days": 7,
        "location": "上一轮暴跌形成的重要支撑",
        "current_price": 100000.0,
        "target_price": 106000.0,
        "profit_space": 6000.0,
        "stop_loss": 2500.0,
        "rr": 2.4,
    },
    {
        "date": "2026-07-10 22:42:57",
        "trend": "大涨结束",
        "days": 7,
        "location": "上一轮暴跌形成的重要支撑",
        "current_price": 100000.0,
        "target_price": 106000.0,
        "profit_space": 6000.0,
        "stop_loss": 2500.0,
        "rr": 2.4,
    },
    {
        "date": "2026-07-10 22:45:21",
        "trend": "大涨结束",
        "days": 7,
        "location": "上一轮暴跌形成的重要支撑",
        "current_price": 100000.0,
        "target_price": 106000.0,
        "profit_space": 6000.0,
        "stop_loss": 2500.0,
        "rr": 2.4,
    },
    {
        "date": "2026-07-10 22:46:49",
        "trend": "大涨结束",
        "days": 7,
        "location": "上一轮暴跌形成的重要支撑",
        "current_price": 100000.0,
        "target_price": 106000.0,
        "profit_space": 6000.0,
        "stop_loss": 2500.0,
        "rr": 2.4,
    },
    {
        "date": "2026-07-10 23:41:28",
        "trend": "大跌结束",
        "days": 7,
        "location": "上一轮暴跌形成的重要支撑",
        "current_price": 100000.0,
        "target_price": 106000.0,
        "profit_space": 6000.0,
        "stop_loss": 2500.0,
        "rr": 2.4,
    },
    {
        "date": "2026-07-10 23:43:09",
        "trend": "大跌结束",
        "days": 10,
        "location": "上一轮暴跌形成的阻力",
        "current_price": 63956.0,
        "target_price": 57989.0,
        "profit_space": 5967.0,
        "stop_loss": 2500.0,
        "rr": 2.39,
    },
]


def main() -> None:
    ensure_data_dir()
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)

    if FILE_PATH.exists():
        stamp = pd.Timestamp.now().strftime("%Y%m%d_%H%M%S")
        bak = BACKUP_DIR / f"analysis_before_restore_{stamp}.csv"
        bak.write_bytes(FILE_PATH.read_bytes())
        print("backup current ->", bak)

    df = pd.DataFrame(RECORDS, columns=HEADER)
    df.to_csv(FILE_PATH, index=False, encoding="utf-8-sig")
    print("restored rows:", len(df))
    print("written ->", FILE_PATH)
    print(df[["date", "trend", "days", "rr"]].to_string(index=False))


if __name__ == "__main__":
    main()