import os
import requests
from flask import Flask, request

app = Flask(__name__)

TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN", "8984025804:AAEzFXiz5Wl49aQ-3q2lU3OnNmmGfV0FaLs")
TELEGRAM_API = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}"

SUPABASE_URL = os.environ.get("SUPABASE_URL", "https://hkphcziaafixdpjdzamc.supabase.co")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY", "sb_publishable_Soe3d0ttx5Sul8ESUGfJ5w_ep41oVAU")

def search_properties(city=None, rooms=None, prop_type=None, max_price=None):
    url = f"{SUPABASE_URL}/rest/v1/properties?select=*"
    if city:
        url += f"&city=eq.{city}"
    if rooms:
        url += f"&rooms=eq.{rooms}"
    if prop_type:
        url += f"&type=eq.{prop_type}"
    if max_price:
        url += f"&price=lte.{max_price}"
    headers = {"apikey": SUPABASE_KEY, "Authorization": f"Bearer {SUPABASE_KEY}"}
    response = requests.get(url, headers=headers)
    return response.json()

def understand_message(text):
    result = {}
    cities = ["الجزائر", "وهران", "قسنطينة", "عنابة", "سطيف", "تلمسان", "بجاية"]
    for city in cities:
        if city in text:
            result["city"] = city
            break
    if any(w in text for w in ["شقة", "appartement"]):
        result["prop_type"] = "شقة"
    elif any(w in text for w in ["فيلا", "villa"]):
        result["prop_type"] = "فيلا"
    elif any(w in text for w in ["محل", "تجاري"]):
        result["prop_type"] = "محل"
    for num in ["1", "2", "3", "4", "5"]:
        if f"{num} غرف" in text or f"{num}غرف" in text:
            result["rooms"] = int(num)
            break
    if "غرفتين" in text:
        result["rooms"] = 2
    if "مليون" in text:
        words = text.split()
        for i, w in enumerate(words):
            if "مليون" in w and i > 0:
                try:
                    result["max_price"] = int(words[i-1]) * 1000000
                except:
                    pass
    return result

def format_results(properties):
    if not properties:
        return "عذراً، لم أجد عقارات تناسب بحثك 😔\n\nجرب:\n• شقة في وهران\n• فيلا 4 غرف\n• محل في قسنطينة"
    msg = f"🏠 وجدت *{len(properties)}* عقار:\n\n"
    for i, p in enumerate(properties[:3], 1):
        msg += f"*{i}. {p.get('title', '')}*\n"
        msg += f"📍 {p.get('city', '')} - {p.get('district', '')}\n"
        msg += f"🛏 {p.get('rooms', '')} غرف | {p.get('type', '')}\n"
        msg += f"💰 {p.get('price', 0):,} دج\n"
        msg += f"📞 {p.get('phone', '')}\n"
        msg += "─────────────\n"
    return msg

def send_message(chat_id, text):
    url = f"{TELEGRAM_API}/sendMessage"
    data = {"chat_id": chat_id, "text": text, "parse_mode": "Markdown"}
    requests.post(url, json=data)

@app.route("/webhook", methods=["POST"])
def webhook():
    data = request.json
    try:
        msg = data["message"]
        chat_id = msg["chat"]["id"]
        text = msg.get("text", "")
        if text in ["/start", "/help"]:
            reply = (
                "مرحباً! 🏠 أنا بوت العقارات الجزائري\n\n"
                "ابحث عن عقارك:\n"
                "• *شقة في الجزائر 3 غرف*\n"
                "• *فيلا في وهران*\n"
                "• *شقة أقل من 5 مليون*\n"
                "• *محل في قسنطينة*"
            )
            send_message(chat_id, reply)
            return "OK", 200
        filters = understand_message(text)
        if not filters:
            reply = "لم أفهم طلبك 😅\n\nجرب مثلاً:\n• *شقة في الجزائر*\n• *فيلا 4 غرف في وهران*"
        else:
            results = search_properties(**filters)
            reply = format_results(results)
        send_message(chat_id, reply)
    except Exception as e:
        print(f"خطأ: {e}")
    return "OK", 200

@app.route("/", methods=["GET"])
def home():
    return "بوت العقارات شغال! 🏠", 200

if __name__ == "__main__":
    app.run(port=5000, debug=True)
