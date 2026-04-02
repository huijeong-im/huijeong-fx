import requests
from datetime import datetime, timedelta

BOT_TOKEN = "8714388886:AAGOSqNwJd0OyvNNIyuFaAOBbPWNcmpnuxc"
CHAT_IDS  = ["8783395762", "7169251813"]

CURRENCIES = {
    "USD": "🇺🇸",
    "JPY": "🇯🇵",
    "EUR": "🇪🇺",
    "GBP": "🇬🇧",
}

def send_telegram(message):
    for chat_id in CHAT_IDS:
        requests.post(
            f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
            data={"chat_id": chat_id, "text": message}
        )

def get_rates(start, end):
    url = f"https://api.frankfurter.app/{start}..{end}?from=EUR&to=USD,JPY,GBP,KRW"
    return requests.get(url).json()

def to_krw(rates_by_date, currency):
    result = {}
    for date, rates in rates_by_date.items():
        if currency == "EUR":
            result[date] = rates["KRW"]
        else:
            result[date] = rates["KRW"] / rates[currency]
    return result

# ── 데이터 수집 ─────────────────────────────────────
today    = datetime.today()
past_32  = (today - timedelta(days=32)).strftime("%Y-%m-%d")
today_str = today.strftime("%Y-%m-%d")

data = get_rates(past_32, today_str)
alerts = []

for currency, flag in CURRENCIES.items():
    krw   = to_krw(data["rates"], currency)
    dates = sorted(krw.keys())

    today_rate     = krw[dates[-1]]
    yesterday_rate = krw[dates[-2]]
    all_rates      = [krw[d] for d in dates]

    # 당일 변동률
    change_pct = (today_rate - yesterday_rate) / yesterday_rate * 100

    # 30일 최저 근접 (하위 20%)
    min_30 = min(all_rates)
    max_30 = max(all_rates)
    pct_from_min = (today_rate - min_30) / (max_30 - min_30) * 100 if max_30 != min_30 else 50

    print(f"{currency}: 당일 {change_pct:.2f}%, 30일 하위 {pct_from_min:.0f}%")

    # ── 조건: 당일 -2% 이상 하락 + 30일 하위 20% ──
    if change_pct <= -2.0 and pct_from_min <= 20:
        rate_str = f"{today_rate*100:,.0f}원 (100엔)" if currency == "JPY" else f"{today_rate:,.0f}원"
        alerts.append(
            f"{flag} {currency}: {rate_str}\n"
            f"   📉 오늘 하락: {change_pct:.1f}%\n"
            f"   📊 30일 위치: 하위 {pct_from_min:.0f}% (최저 근접!)"
        )

# ── 알림 발송 ───────────────────────────────────────
if alerts:
    msg  = "🚨 매수 타이밍 알림!\n"
    msg += "━━━━━━━━━━━━━━━━━━\n"
    msg += "\n\n".join(alerts)
    msg += "\n\n✅ 조건: 당일 -2% 이상 하락 + 30일 최저 근접\n💡 지금이 매수 고려 시점입니다!"
    print(msg)
    send_telegram(msg)
    print("📨 알림 발송 완료!")
else:
    print("✅ 조건 미충족 — 알림 없음")
