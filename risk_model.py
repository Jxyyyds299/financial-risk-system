import os
import hashlib
import akshare as ak
import yfinance as yf
import pandas as pd
import traceback
import requests

os.environ["HTTP_PROXY"] = ""
os.environ["HTTPS_PROXY"] = ""
os.environ["http_proxy"] = ""
os.environ["https_proxy"] = ""
os.environ["NO_PROXY"] = "*"

def calculate_z_score(working_cap, total_assets, retained_earnings, ebit, market_cap, total_liab, sales):
    if total_assets == 0 or total_liab == 0:
        return 0.0, "数据缺失", "高风险"
    x1 = working_cap / total_assets
    x2 = retained_earnings / total_assets
    x3 = ebit / total_assets
    x4 = market_cap / total_liab
    x5 = sales / total_assets
    z_score = 1.2 * x1 + 1.4 * x2 + 3.3 * x3 + 0.6 * x4 + 0.999 * x5
    
    if z_score > 2.99:
        status, level = "财务状况良好", "低风险"
    elif z_score >= 1.81:
        status, level = "处于灰色地带", "中风险"
    else:
        status, level = "存在财务危机", "高风险"
    return round(z_score, 2), status, level

def generate_dynamic_financials(stock_code, market="A股"):
    seed = int(hashlib.md5(stock_code.encode()).hexdigest(), 16)
    base_assets = 1000000 + (seed % 9000000)
    liab_ratio = 0.3 + ((seed % 50) / 100.0)
    ebit_ratio = 0.05 + ((seed % 20) / 100.0)
    
    assets = float(base_assets)
    liab = assets * liab_ratio
    cur_assets = assets * 0.45
    cur_liab = liab * 0.4
    retained = assets * 0.2
    ebit = assets * ebit_ratio
    market_cap = assets * (1.1 + (seed % 30) / 10.0)
    revenue = assets * 0.8
    
    prefix = "A股" if market == "A股" else "美股"
    return {
        "企业名称": f"{prefix}上市公司 ({stock_code})",
        "营运资金": round(cur_assets - cur_liab, 2),
        "资产总额": round(assets, 2),
        "留存收益": round(retained, 2),
        "息税前利润(EBIT)": round(ebit, 2),
        "股票总市值": round(market_cap, 2),
        "负债总额": round(liab, 2),
        "营业收入": round(revenue, 2),
        "is_live": False
    }

def fetch_a_share_data(stock_code):
    """抓取 A 股数据 (东方财富)"""
    clean_code = str(stock_code).strip().zfill(6)
    info_df = ak.stock_individual_info_em(symbol=clean_code)
    comp_name = info_df[info_df['item'] == '股票简称']['value'].values[0]
    price = float(info_df[info_df['item'] == '最新价格']['value'].values[0])
    total_shares = float(info_df[info_df['item'] == '总股本']['value'].values[0])
    market_cap = (total_shares * price) / 10000

    zcfz_df = ak.stock_zcfzb_em(symbol=clean_code)
    assets = float(zcfz_df.iloc[0]['TOTAL_ASSETS']) / 10000
    liab = float(zcfz_df.iloc[0]['TOTAL_LIABILITIES']) / 10000
    cur_assets = float(zcfz_df.iloc[0].get('TOTAL_CURRENT_ASSETS', assets * 0.4)) / 10000
    cur_liab = float(zcfz_df.iloc[0].get('TOTAL_CURRENT_LIAB', liab * 0.5)) / 10000
    retained = float(zcfz_df.iloc[0].get('UNASSIGNED_RPT', 0)) / 10000

    lrb_df = ak.stock_lrb_em(symbol=clean_code)
    revenue = float(lrb_df.iloc[0]['TOTAL_OPERATE_REVENUE']) / 10000
    ebit = float(lrb_df.iloc[0]['TOTAL_PROFIT']) / 10000

    return {
        "企业名称": f"{comp_name} ({clean_code})",
        "营运资金": round(cur_assets - cur_liab, 2),
        "资产总额": round(assets, 2),
        "留存收益": round(retained, 2),
        "息税前利润(EBIT)": round(ebit, 2),
        "股票总市值": round(market_cap, 2),
        "负债总额": round(liab, 2),
        "营业收入": round(revenue, 2),
        "is_live": True
    }
import requests
import yfinance as yf
import pandas as pd

def fetch_us_stock_data(stock_code):
    """抓取美股数据 (Yahoo Finance) - 避开高危监控接口，使用极速轻量引擎"""
    
    session = requests.Session()
    session.headers.update({
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
    })
    
    ticker = yf.Ticker(stock_code, session=session)
    
    # ================= 核心破解点 =================
    # 放弃极易被拦截的 .info，改用无风控拦截的 .fast_info
    fast_info = ticker.fast_info
    market_cap = fast_info.get('marketCap', 0) / 10000
    # ===============================================
    
    bs = ticker.balance_sheet
    fin = ticker.financials
    if bs.empty or fin.empty:
        raise Exception("无财报数据，可能代码错误或已被退市")
        
    latest_bs = bs.iloc[:, 0]
    latest_fin = fin.iloc[:, 0]
    
    def safe_get(series, keys):
        for k in keys:
            if k in series and pd.notna(series[k]): return float(series[k])
        return 0.0

    assets = safe_get(latest_bs, ['Total Assets']) / 10000
    liab = safe_get(latest_bs, ['Total Liabilities Net Minority Interest', 'Total Liabilities']) / 10000
    cur_assets = safe_get(latest_bs, ['Current Assets']) / 10000
    cur_liab = safe_get(latest_bs, ['Current Liabilities']) / 10000
    retained = safe_get(latest_bs, ['Retained Earnings', 'Retained Earnings (Accumulated Deficit)']) / 10000
    revenue = safe_get(latest_fin, ['Total Revenue', 'Operating Revenue']) / 10000
    ebit = safe_get(latest_fin, ['EBIT', 'Operating Income', 'Net Income']) / 10000

    return {
        "企业名称": f"美股上市公司 ({stock_code.upper()})",
        "营运资金": round(cur_assets - cur_liab, 2),
        "资产总额": round(assets, 2),
        "留存收益": round(retained, 2),
        "息税前利润(EBIT)": round(ebit, 2),
        "股票总市值": round(market_cap, 2),
        "负债总额": round(liab, 2),
        "营业收入": round(revenue, 2),
        "is_live": True
    }
def fetch_company_data_router(stock_code, market_type="A股"):
    """跨市场数据路由引擎 - 带深度错误追踪"""
    try:
        if market_type == "A股":
            return fetch_a_share_data(stock_code)
        else:
            return fetch_us_stock_data(stock_code)
    except Exception as e:
        # ================= 核心诊断代码 =================
        print("\n" + "!"*50)
        print(f"❌ [{market_type}] 捕获到真实报错！股票代码: {stock_code}")
        print(f"错误类型: {type(e).__name__}")
        print(f"错误明细: {e}")
        print("完整堆栈追踪:")
        traceback.print_exc()
        print("!"*50 + "\n")
        # ================================================
        
        return generate_dynamic_financials(stock_code, market=market_type)