from __future__ import annotations

import argparse
import os
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from tushare_tools.interfaces.daily import DailyParams, fetch_daily
from tushare_tools.pro import get_pro


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Fetch Tushare daily (历史日线).")
    p.add_argument("--token", default=None, help="Tushare PRO token (or env TUSHARE_TOKEN).")
    p.add_argument("--ts-code", default="", help="股票代码(可多只, 逗号分隔), 例如 600000.SH,000001.SZ")
    p.add_argument("--trade-date", default="", help="交易日期 YYYYMMDD (可选)")
    p.add_argument("--start-date", default="", help="开始日期 YYYYMMDD (可选)")
    p.add_argument("--end-date", default="", help="结束日期 YYYYMMDD (可选)")
    p.add_argument(
        "--fields",
        default="",
        help='Comma separated field list (optional). Example: "ts_code,trade_date,open,close"',
    )
    p.add_argument(
        "--output",
        default="data/daily.parquet",
        help="Output path (.csv or .parquet). Default: data/daily.parquet",
    )
    return p.parse_args()


def main() -> None:
    args = _parse_args()
    pro = get_pro(args.token)

    fields = [x.strip() for x in args.fields.split(",") if x.strip()] if args.fields else None
    df = fetch_daily(
        pro,
        params=DailyParams(
            ts_code=args.ts_code,
            trade_date=args.trade_date,
            start_date=args.start_date,
            end_date=args.end_date,
        ),
        fields=fields,
    )

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)

    if out.suffix.lower() == ".csv":
        df.to_csv(out, index=False, encoding="utf-8-sig")
    elif out.suffix.lower() == ".parquet":
        df.to_parquet(out, index=False)
    else:
        raise SystemExit(f"Unsupported output format: {out.suffix} (use .csv or .parquet)")

    print(f"rows={len(df)} cols={len(df.columns)} -> {out}")


if __name__ == "__main__":
    os.environ.setdefault("PYTHONUTF8", "1")
    main()

