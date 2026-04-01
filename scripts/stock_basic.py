from __future__ import annotations

import argparse
import csv
from pathlib import Path
import sys
import time

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from tushare_tools.interfaces.stock_basic import StockBasicParams, call_stock_basic
from tushare_tools.pro import resolve_token


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Fetch Tushare stock_basic (股票列表).")
    p.add_argument("--token", default=None, help="Tushare PRO token (or env TUSHARE_TOKEN).")
    p.add_argument("--list-status", default="L", help="L=上市, D=退市, P=暂停上市, 空=全部")
    p.add_argument("--exchange", default="", help="SSE/SZSE/BSE (optional)")
    p.add_argument("--market", default="", help="主板/创业板/科创板/CDR/北交所 (optional)")
    p.add_argument("--is-hs", default="", help="是否沪深港通标的: N/H/S (optional)")
    p.add_argument(
        "--cache-ttl",
        type=int,
        default=0,
        help="If output exists and is newer than TTL seconds, reuse it (avoid API calls). Default: 0 (disable).",
    )
    p.add_argument(
        "--output",
        default="data/stock_basic.csv",
        help="Output path (.csv). Default: data/stock_basic.csv",
    )
    return p.parse_args()


def main() -> None:
    args = _parse_args()
    out = Path(args.output)
    if out.suffix.lower() != ".csv":
        raise SystemExit(f"Unsupported output format: {out.suffix} (use .csv)")

    if args.cache_ttl > 0 and out.exists():
        age_s = time.time() - out.stat().st_mtime
        if age_s <= args.cache_ttl:
            print(f"cache_hit age_s={int(age_s)} -> {out}")
            return

    token = resolve_token(args.token)

    fields, items = call_stock_basic(
        token=token,
        params=StockBasicParams(
            list_status=args.list_status,
            exchange=args.exchange,
            market=args.market,
            is_hs=args.is_hs,
        ),
    )

    out.parent.mkdir(parents=True, exist_ok=True)

    with out.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(fields)
        w.writerows(items)

    print(f"rows={len(items)} cols={len(fields)} -> {out}")


if __name__ == "__main__":
    main()

