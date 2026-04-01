import os
import tushare as ts

pro = ts.pro_api(os.environ["TUSHARE_TOKEN"])

df = pro.daily(
    ts_code="600000.SH,000001.SZ,600519.SH,588090.SS,159682.SZ,159915.SZ",
    start_date="20260331",
    end_date="20260331",
    fields="ts_code,trade_date,open,high,low,close,pre_close,change,pct_chg,vol,amount",
)
print(df)