from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import yfinance as yf
import time
import urllib.request
import urllib.parse
import json
import xml.etree.ElementTree as ET
import pandas as pd
from datetime import datetime

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

cache = {}
CACHE_TTL = 600  

TICKER_MAP = {
    "삼성전자": "005930.KS", "카카오": "035720.KS", "현대차": "005380.KS", 
    "네이버": "035420.KS", "naver": "035420.KS", "에코프로": "086520.KQ",
    "마이크론": "MU", "서클인터넷": "CRCL", "서클": "CRCL", "팔란티어": "PLTR",
    "엔비디아": "NVDA", "애플": "AAPL", "테슬라": "TSLA", "비트코인": "BTC-USD",
    "크라우드스트라이크": "CRWD", "데이터독": "DDOG", "우버": "UBER", "쿠팡": "CPNG", 
    "스포티파이": "SPOT", "마이크로스트레티지": "MSTR", "ARM": "ARM",
    "알리바바": "BABA", "징동닷컴": "JD", "시그나": "CI",
    "프록터앤갬블": "PG", "코스트코": "COST", "월마트": "WMT",
    "일라이릴리": "LLY", "노보노디스크": "NVO", "퍼스트솔라": "FSLR", "엔페이즈": "ENPH",
    "록히드마틴": "LMT", "로켓랩": "RKLB", "콘스텔레이션": "CEG", "비스트라": "VST",
    "JP모건": "JPM", "뱅크오브아메리카": "BAC"
}

# 🔥 [V16.0 킬러 1] 라이벌 레이더 DB (주요 종목의 경쟁사를 자동 매핑)
COMPETITORS_DB = {
    "NVDA": ["AMD", "INTC"], "AAPL": ["MSFT", "GOOGL"], "TSLA": ["F", "RIVN"],
    "CRWD": ["PANW", "FTNT"], "MU": ["WDC", "INTC"], "PLTR": ["SNOW", "DDOG"],
    "005930.KS": ["000660.KS", "005380.KS"], "035420.KS": ["035720.KS"],
    "LLY": ["NVO", "PFE"], "NVO": ["LLY"], "META": ["GOOGL", "SNAP"], "AMZN": ["WMT", "SHOP"]
}

DICT = {
    'KO': {'err': '데이터를 찾을 수 없습니다.', 'news_err': '뉴스 로딩 실패', 'buy': '매수 우위', 'sell': '비중 축소', 'hold': '관망/보합', 'pos': '긍정적',
           'act_buy': '💡 분할 매수 접근 유효', 'act_sell': '⚠️ 비중 축소 권장', 'act_hold': '👀 관망 및 홀딩', 'act_pos': '🚀 저점 매수 기회',
           'tag_uv': '💎 저평가', 'tag_roe': '👑 고효율', 'tag_mar': '🔥 고마진', 'tag_gw': '🚀 폭풍성장', 'tag_div': '💰 고배당', 'tag_sur': '🎉 어닝 서프라이즈',
           'mbti_1': '🎢 롤러코스터', 'mbti_2': '🐢 국밥배당형', 'mbti_3': '🚀 로켓성장형', 'mbti_4': '🪨 바위거북이', 'mbti_5': '🏢 스탠다드',
           'rsn_buy': 'Big Iron AI: 월가 매수 쏠림 및 목표가 상향 기대감.', 'rsn_sell': 'Big Iron AI: 보수적인 전망 및 실적 우려 잔존.', 
           'rsn_pos': 'Big Iron AI: 목표가 대비 강력한 저평가 구간 진입.', 'rsn_hold': 'Big Iron AI: 시장 눈치보기 및 박스권 횡보 중.',
           'news_params': 'hl=ko&gl=KR&ceid=KR:ko', 'report_query': '목표가 상향 OR 모건스탠리 OR 골드만삭스 주식 리포트'},
    'EN': {'err': 'Data not found.', 'news_err': 'Failed to load news', 'buy': 'Strong Buy', 'sell': 'Reduce', 'hold': 'Hold', 'pos': 'Positive',
           'act_buy': '💡 Accumulate', 'act_sell': '⚠️ Reduce exposure', 'act_hold': '👀 Hold/Wait', 'act_pos': '🚀 Buy the dip',
           'tag_uv': '💎 Undervalued', 'tag_roe': '👑 High ROE', 'tag_mar': '🔥 High Margin', 'tag_gw': '🚀 Hyper Growth', 'tag_div': '💰 High Div', 'tag_sur': '🎉 Earn Surprise',
           'mbti_1': '🎢 Rollercoaster', 'mbti_2': '🐢 Solid Dividend', 'mbti_3': '🚀 Rocket Growth', 'mbti_4': '🪨 Rock Turtle', 'mbti_5': '🏢 Standard',
           'rsn_buy': 'Big Iron AI: Consensus heavily leaning BUY.', 'rsn_sell': 'Big Iron AI: Conservative outlook pressing stock.', 
           'rsn_pos': 'Big Iron AI: Undervalued compared to target.', 'rsn_hold': 'Big Iron AI: Moving within range.',
           'news_params': 'hl=en-US&gl=US&ceid=US:en', 'report_query': 'Stock upgrade Morgan Stanley OR Goldman Sachs'},
}
for lang in ['JA', 'DE', 'ES', 'IT']: DICT[lang] = DICT['EN']

def get_google_news(query, lang="KO"):
    try:
        t = DICT.get(lang, DICT['EN'])
        safe_query = urllib.parse.quote(f"{query} stock")
        url = f"https://news.google.com/rss/search?q={safe_query}&{t['news_params']}"
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        response = urllib.request.urlopen(req)
        root = ET.fromstring(response.read())
        news_list = [{"title": item.find('title').text, "link": item.find('link').text} for item in root.findall('.//item')[:4]]
        return news_list if news_list else [{"title": t['err'], "link": ""}]
    except: return [{"title": DICT.get(lang, DICT['EN'])['news_err'], "link": ""}]

def get_real_ticker(search_query):
    try:
        url = f"https://query2.finance.yahoo.com/v1/finance/search?q={urllib.parse.quote(search_query)}"
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        response = urllib.request.urlopen(req)
        data = json.loads(response.read())
        if data.get('quotes') and len(data['quotes']) > 0: return data['quotes'][0]['symbol']
    except: pass
    return search_query.upper()

def fmt(val, is_pct=False):
    if val is None or val == "": return "N/A"
    try: return f"{round(float(val) * 100, 1)}%" if is_pct else str(round(float(val), 2))
    except: return "N/A"

def format_money(mc, ticker):
    if not mc or pd.isna(mc): return "N/A"
    is_kr = ".KS" in ticker or ".KQ" in ticker
    val = abs(float(mc))
    sign = "-" if float(mc) < 0 else ""
    if is_kr: return f"{sign}{round(val/1000000000000,1)}T" if val >= 1000000000000 else f"{sign}{int(val//100000000)}억"
    return f"{sign}${round(val/1000000000, 1)}B" if val >= 1000000000 else f"{sign}${round(val/1000000, 1)}M"

@app.get("/api/reports")
def get_wallstreet_reports(lang: str = "KO"):
    try:
        t = DICT.get(lang, DICT['EN'])
        safe_query = urllib.parse.quote(t['report_query'])
        url = f"https://news.google.com/rss/search?q={safe_query}&{t['news_params']}"
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        root = ET.fromstring(urllib.request.urlopen(req).read())
        news_list = [{"title": item.find('title').text, "link": item.find('link').text} for item in root.findall('.//item')[:15]]
        if not news_list: news_list = [{"title": "Global Market Update: Key Insights", "link": "https://finance.yahoo.com/"}]
        return {"status": "success", "reports": news_list}
    except Exception as e: return {"status": "error", "message": str(e), "reports": [{"title": "Market Data delayed.", "link": "https://finance.yahoo.com/"}]}

@app.get("/api/analyze/{raw_input}")
def analyze_stock(raw_input: str, lang: str = "KO"):
    t = DICT.get(lang, DICT['EN'])
    search_key = raw_input.strip()
    actual_ticker = TICKER_MAP.get(search_key.lower(), get_real_ticker(search_key))

    cache_key = f"{actual_ticker}_{lang}"
    current_time = time.time() 
    if cache_key in cache and (current_time - cache[cache_key]['timestamp'] < CACHE_TTL):
        return cache[cache_key]['data']

    try:
        stock = yf.Ticker(actual_ticker)
        info = stock.info
        if not info or ('currentPrice' not in info and 'previousClose' not in info):
            return {"status": "error", "message": t['err']}

        price = info.get('currentPrice', info.get('previousClose', 0))
        target_price = info.get('targetMeanPrice', 0)
        recommendation = info.get('recommendationKey', 'none').lower()
        
        upside_pct = ((target_price - price) / price) * 100 if target_price > 0 and price > 0 else 0
        upside_str = f"+{round(upside_pct, 1)}%" if upside_pct > 0 else (f"{round(upside_pct, 1)}%" if upside_pct < 0 else "N/A")

        per, pbr, psr = info.get('trailingPE'), info.get('priceToBook'), info.get('priceToSalesTrailing12Months')
        roe, profit_margin, rev_growth = info.get('returnOnEquity'), info.get('profitMargins'), info.get('revenueGrowth')
        beta, div_yield = info.get('beta', 1.0), info.get('dividendYield', 0)
        low_52, high_52 = info.get('fiftyTwoWeekLow', 0), info.get('fiftyTwoWeekHigh', 0)
        market_cap = format_money(info.get('marketCap'), actual_ticker)

        # 🔥 [V16.0 킬러 2] 어닝 캘린더 (실적발표 D-Day 계산)
        earnings_dday = ""
        try:
            timestamp = info.get('earningsTimestamp') or info.get('earningsTimestampStart')
            if timestamp:
                dt = datetime.fromtimestamp(timestamp)
                days_left = (dt - datetime.now()).days
                if days_left >= 0:
                    earnings_dday = f"D-{days_left} ({dt.strftime('%m/%d')})"
        except: pass

        # 🔥 [V16.0 킬러 3] 복리 스노우볼 계산 (월 배당금 추정)
        div_snowball_krw = ""
        div_snowball_usd = ""
        if div_yield and div_yield > 0:
            krw_val = int((div_yield / 12) * 10000000) # 1천만원 투자 가정
            usd_val = int((div_yield / 12) * 10000)    # 1만불 투자 가정
            div_snowball_krw = f"약 {krw_val:,}원"
            div_snowball_usd = f"Approx ${usd_val:,}"

        # 🔥 [V16.0 킬러 1] 라이벌 레이더 시세 수집
        competitors_data = []
        comps = COMPETITORS_DB.get(actual_ticker, [])
        for comp in comps:
            try:
                hist = yf.Ticker(comp).history(period="5d")
                if len(hist) >= 2:
                    c_prev = hist['Close'].iloc[-2]
                    c_price = hist['Close'].iloc[-1]
                    c_pct = ((c_price - c_prev) / c_prev) * 100
                    sign = "+" if c_pct > 0 else ""
                    competitors_data.append(f"{comp} {sign}{round(c_pct,1)}%")
            except: pass

        quarterly_data = []
        is_surprise = False
        try:
            q_stmt = stock.quarterly_income_stmt
            if not q_stmt.empty:
                for d in q_stmt.columns[:4]:
                    rev = q_stmt.loc['Total Revenue', d] if 'Total Revenue' in q_stmt.index else 0
                    op_inc = q_stmt.loc['Operating Income', d] if 'Operating Income' in q_stmt.index else (q_stmt.loc['Net Income', d] if 'Net Income' in q_stmt.index else 0)
                    quarterly_data.append({"date": d.strftime('%y/%m'), "revenue": format_money(rev, actual_ticker), "op_income": format_money(op_inc, actual_ticker), "raw_rev": float(rev) if pd.notna(rev) else 0, "raw_op": float(op_inc) if pd.notna(op_inc) else 0})
                quarterly_data.reverse()
                if len(quarterly_data) >= 2 and quarterly_data[-2]['raw_op'] != 0:
                    curr_op, prev_op = quarterly_data[-1]['raw_op'], quarterly_data[-2]['raw_op']
                    if (prev_op < 0 and curr_op > 0) or (prev_op > 0 and curr_op > prev_op * 1.5): is_surprise = True
        except: pass

        tags = []
        if is_surprise: tags.append(t['tag_sur'])
        if per and 0 < per < 12: tags.append(t['tag_uv'])
        if roe and roe > 0.15: tags.append(t['tag_roe'])
        if profit_margin and profit_margin > 0.20: tags.append(t['tag_mar'])
        if rev_growth and rev_growth > 0.25: tags.append(t['tag_gw'])
        if div_yield and div_yield > 0.04: tags.append(t['tag_div'])

        stock_mbti = t['mbti_5']
        if beta > 1.5: stock_mbti = t['mbti_1']
        elif div_yield and div_yield > 0.03 and beta < 0.9: stock_mbti = t['mbti_2']
        elif rev_growth and rev_growth > 0.2: stock_mbti = t['mbti_3']
        elif beta < 0.5: stock_mbti = t['mbti_4']

        inst_own = info.get('heldPercentInstitutions', 0)
        insider_own = info.get('heldPercentInsiders', 0)

        signal, short_reason, action_plan = t['hold'], t['rsn_hold'], t['act_hold']
        if "buy" in recommendation: signal, short_reason, action_plan = t['buy'], t['rsn_buy'], t['act_buy']
        elif "sell" in recommendation or "underperform" in recommendation: signal, short_reason, action_plan = t['sell'], t['rsn_sell'], t['act_sell']
        elif target_price and target_price > price * 1.05: signal, short_reason, action_plan = t['pos'], t['rsn_pos'], t['act_pos']

        ai_quant_summary = short_reason
        if is_surprise: ai_quant_summary = t['tag_sur'] + "! " + t['rsn_buy']

        res = {
            "status": "success", "original_search": search_key, "ticker": actual_ticker, 
            "signal": signal, "short_reason": short_reason, "ai_quant_summary": ai_quant_summary,
            "action_plan": action_plan,
            "price": str(price), "target_price": str(target_price) if target_price else "N/A", "upside_potential": upside_str,
            "stock_mbti": stock_mbti, "fundamental_tags": tags,
            "earnings_dday": earnings_dday, # 신규!
            "div_snowball_krw": div_snowball_krw, # 신규!
            "div_snowball_usd": div_snowball_usd, # 신규!
            "competitors": competitors_data, # 신규!
            "vip_data": {"sleep_score": max(0, min(100, int(100 - (beta * 20) + (div_yield * 500 if div_yield else 0)))), "inst_own": f"{round(inst_own * 100, 1)}%" if inst_own else 'N/A', "insider_own": f"{round(insider_own * 100, 2)}%" if insider_own else 'N/A'},
            "financials": {"per": fmt(per), "pbr": fmt(pbr), "psr": fmt(psr), "roe": fmt(roe, True), "margin": fmt(profit_margin, True), "rev_growth": fmt(rev_growth, True), "market_cap": market_cap, "div_yield": fmt(div_yield, True), "low_52": str(low_52), "high_52": str(high_52)},
            "quant_scores": {"value": max(0, min(100, int(100 - (per * 1.5)))) if per and per > 0 else 50, "growth": max(0, min(100, int(50 + (rev_growth * 150)))) if rev_growth else 50, "safety": max(0, min(100, int(100 - (beta * 20) + (div_yield * 500 if div_yield else 0))))},
            "quarterly_data": quarterly_data, "news": get_google_news(search_key, lang)
        }
        cache[cache_key] = {"data": res, "timestamp": current_time}
        return res
    except Exception as e: return {"status": "error", "message": f"Error: {e}"}