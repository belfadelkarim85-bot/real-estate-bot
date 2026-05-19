import os
import requests
from flask import Flask, request

app = Flask(__name__)

# ==========================================
# إعدادات Supabase
# ==========================================
import os
SUPABASE_URL = os.environ.get("SUPABASE_URL", "https://hkphcziaafixdpjdzamc.supabase.co")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY", "sb_publishable_Soe3d0ttx5Sul8ESUGfJ5w_ep41oVAU")

# ==========================================
# إعدادات واتساب (ستملأها لاحقاً)
# ==========================================
WHATSAPP_TOKEN = "ضع_توكن_واتساب_هنا"
WHATSAPP_PHONE_ID = "ضع_رقم_الهاتف_هنا"
VERIFY_TOKEN = "real_estate_bot_2026"

# ==========================================
# دالة البحث في قاعدة البيانات
# ==========================================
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

    headers = {
        "apikey": SUPABASE_KEY,
        "Authorization": f"Bearer {SUPABASE_KEY}"
    }

    response = requests.get(url, headers=headers)
    return response.json()

# ==========================================
# دالة فهم رسالة العميل
# ==========================================
def understand_message(text):
    text = text.lower()
    result = {}

    # فهم المدينة
    cities = ["الجزائر", "وهران", "قسنطينة", "عنابة", "سطيف", "تلمسان"]
    for city in cities:
        if city in text:
            result["city"] = city
            break

    # فهم نوع العقار
    if any(w in text for w in ["شقة", "apartment"]):
        result["type"] = "شقة"
    elif any(w in text for w in ["فيلا", "villa"]):
        result["type"] = "فيلا"
    elif any(w in text for w in ["محل", "تجاري"]):
        result["type"] = "محل"

    # فهم عدد الغرف
    for num, word in [("1","غرفة"),("2","غرفتين"),("3","3 غرف"),("4","4 غرف"),("5","5 غرف")]:
        if word in text or f"{num} غرف" in text:
            result["rooms"] = int(num)
            break

    # فهم السعر
    if "مليون" in text:
        words = text.split()
        for i, w in enumerate(words):
            if "مليون" in w and i > 0:
                try:
                    result["max_price"] = int(words[i-1]) * 1000000
                except:
                    pass

    return result

# ==========================================
# دالة تحويل النتائج لرسالة واتساب
# ==========================================
def format_results(properties):
    if not properties:
        return "عذراً، لم أجد عقارات تناسب بحثك 😔\n\nجرب البحث بمعايير أخرى أو تواصل معنا مباشرة."

    msg = f"🏠 وجدت {len(properties)} عقار:\n\n"
    for i, p in enumerate(properties[:3], 1):  # أظهر 3 فقط
        msg += f"*{i}. {p['title']}*\n"
        msg += f"📍 {p['city']} - {p['district']}\n"
        msg += f"🛏 {p['rooms']} غرف | {p['type']}\n"
        msg += f"💰 {p['price']:,} دج\n"
        msg += f"📞 {p['phone']}\n"
        msg += "─────────────\n"

    return msg

# ==========================================
# دالة إرسال رسالة واتساب
# ==========================================
def send_whatsapp_message(phone, message):
    url = f"https://graph.facebook.com/v18.0/{WHATSAPP_PHONE_ID}/messages"
    headers = {
        "Authorization": f"Bearer {WHATSAPP_TOKEN}",
        "Content-Type": "application/json"
    }
    data = {
        "messaging_product": "whatsapp",
        "to": phone,
        "text": {"body": message}
    }
    requests.post(url, json=data, headers=headers)

# ==========================================
# استقبال رسائل واتساب
# ==========================================
@app.route("/webhook", methods=["GET"])
def verify():
    if request.args.get("hub.verify_token") == VERIFY_TOKEN:
        return request.args.get("hub.challenge")
    return "خطأ", 403

@app.route("/webhook", methods=["POST"])
def webhook():
    data = request.json
    try:
        msg = data["entry"][0]["changes"][0]["value"]["messages"][0]
        phone = msg["from"]
        text = msg["text"]["body"]

        # فهم الرسالة
        filters = understand_message(text)

        # إذا ما فهمنا شيء - أرسل قائمة المساعدة
        if not filters:
            reply = (
                "مرحباً! 🏠 أنا بوت العقارات\n\n"
                "يمكنك البحث بهذا الشكل:\n"
                "• *شقة في الجزائر 3 غرف*\n"
                "• *فيلا في وهران*\n"
                "• *محل في قسنطينة*\n\n"
                "أو حدد الميزانية: *شقة أقل من 5 مليون*"
            )
        else:
            # ابحث في قاعدة البيانات
            results = search_properties(**filters)
            reply = format_results(results)

        send_whatsapp_message(phone, reply)

    except Exception as e:
        print(f"خطأ: {e}")

    return "OK", 200

# ==========================================
# تشغيل البوت
# ==========================================
if __name__ == "__main__":
    app.run(port=5000, debug=True)
