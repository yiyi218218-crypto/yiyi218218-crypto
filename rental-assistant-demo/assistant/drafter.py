"""Language detection, classification and reply drafting.

Uses OpenAI when OPENAI_API_KEY is set; otherwise a deterministic offline
drafter, so the demo and tests run with no key and no network.
"""
import os
import re

SAFE = {"PICKUP", "RETURN", "WELCOME"}
SENSITIVE = {"DAMAGE", "REFUND", "PAYMENT", "OTHER"}


def detect_language(text):
    if re.search(r"[\u3040-\u30ff]", text):
        return "ja"
    if re.search(r"\b(posso|reembolso|obrigad[oa]|cancelar|hoje)\b", text, re.I):
        return "pt"
    if re.search(r"\b(hola|gracias|reembolso|recoger)\b", text, re.I):
        return "es"
    return "en"


def classify(text):
    t = text.lower()
    if any(k in t for k in ("scratch", "damage", "dent", "accident", "charged")):
        return "DAMAGE"
    if any(k in t for k in ("refund", "reembolso", "cancel")):
        return "REFUND"
    if any(k in t for k in ("card", "payment", "deposit", "pay ")):
        return "PAYMENT"
    if any(k in t for k in ("pick up", "pickup", "collect")):
        return "PICKUP"
    if any(k in t for k in ("return", "返却", "drop off")):
        return "RETURN"
    if any(k in t for k in ("booked", "thanks", "thank you")):
        return "WELCOME"
    return "OTHER"


def _offline_draft(category, lang, first, res, returning):
    pickup_date, pickup_time = res["pickup"].split()
    ret_date, ret_time = res["return"].split()
    if category == "PICKUP":
        hi = f"Welcome back, {first}!" if returning else f"Hi {first},"
        return f"{hi} Your {res['vehicle']} is ready from {pickup_time} on {pickup_date} at our {res['location']}."
    if category == "RETURN":
        if lang == "ja":
            return f"ご返却は{ret_date} {ret_time}です。ご不明点があればお知らせください。"
        return f"Hi {first}, your return is {ret_date} at {ret_time}. Let us know if you have questions."
    if category == "WELCOME":
        return (f"Welcome, {first}! Your {res['vehicle']} is booked for {pickup_date} at {pickup_time}. "
                "Bring your driver's license and the card used to book.")
    if lang == "pt":
        return f"Obrigado, {first}. O proprietário vai verificar sua reserva e responder em breve."
    return f"Thanks for letting us know, {first}. I've passed this to the owner, who will reply shortly."


def draft_reply(category, lang, customer, res, returning):
    first = customer.split()[0]
    if os.environ.get("OPENAI_API_KEY"):
        from openai import OpenAI  # optional dependency
        client = OpenAI()
        prompt = (f"You are a car rental assistant. Reply briefly in language '{lang}'. "
                  f"Customer {customer} ({'returning' if returning else 'new'}), category {category}, "
                  f"reservation {res}. Never promise refunds or waive charges.")
        out = client.chat.completions.create(model="gpt-4o-mini",
                                             messages=[{"role": "user", "content": prompt}])
        return out.choices[0].message.content.strip()
    return _offline_draft(category, lang, first, res, returning)
