import os
import re
import smtplib
from email.message import EmailMessage
from datetime import datetime
from playwright.sync_api import sync_playwright

TARGET_URL = (
    "https://www.agoda.com/zh-hk/hotel-on-off/hotel/tokyo-jp.html"
    "?finalPriceView=1&adults=2&children=0&rooms=1"
    "&checkIn=2026-12-12&los=4&currencyCode=HKD"
)

GMAIL_SENDER = os.environ["GMAIL_SENDER"]
GMAIL_APP_PASSWORD = os.environ["GMAIL_APP_PASSWORD"].replace(" ", "")
GMAIL_RECEIVER = os.environ["GMAIL_RECEIVER"]

SOLD_OUT_PHRASES = [
    "我們已無空房",
    "此日期已無空房",
    "目前已無空房",
    "已售罄",
    "Sold out",
    "no rooms available",
    "We're sold out",
]

def send_email_alert(subject: str, body: str):
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = GMAIL_SENDER
    msg["To"] = GMAIL_RECEIVER
    msg.set_content(body)

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
        smtp.login(GMAIL_SENDER, GMAIL_APP_PASSWORD)
        smtp.send_message(msg)
    print("Email alert sent successfully!")

def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            locale="zh-HK",
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/131.0.0.0 Safari/537.36"
            ),
        )
        page = context.new_page()

        try:
            page.goto(TARGET_URL, wait_until="domcontentloaded", timeout=60000)
            page.wait_for_timeout(8000)

            body_text = page.inner_text("body")
            is_sold_out = any(phrase.lower() in body_text.lower() for phrase in SOLD_OUT_PHRASES)
            has_hkd_price = bool(re.search(r"HK\$\s?[\d,]+", body_text))

            now = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")

            if not is_sold_out and has_hkd_price:
                subject = "🚨 HOTEL ON/OFF Tokyo is BACK IN STOCK (Dec 12–16)"
                body = (
                    f"A room just opened up for HOTEL ON/OFF (Dec 12–16, 2026, 2 adults)!\n\n"
                    f"Book immediately here:\n{TARGET_URL}"
                )
                print(f"[{now}] {subject}")
                send_email_alert(subject, body)
            else:
                print(f"[{now}] Still sold out.")
        finally:
            browser.close()

if __name__ == "__main__":
    main()
