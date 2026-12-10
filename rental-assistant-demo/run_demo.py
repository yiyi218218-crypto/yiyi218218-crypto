"""Run: python run_demo.py   (no API key needed; set OPENAI_API_KEY to use OpenAI)."""
import json
from assistant.pipeline import Assistant
from assistant.store import Store

data = json.load(open("data/sample_data.json", encoding="utf-8"))
outbox, alerts = [], []
bot = Assistant(Store(), data["reservations"], data["past_rentals"],
                send_fn=lambda c, t: outbox.append((c, t)),
                notify_fn=alerts.append)

for m in data["messages"]:
    r = bot.handle(m)
    print(f"{r['id']}: {r['action']:<16} {r.get('category', ''):<8} {r.get('lang', '')}")
    if r.get("draft"):
        print(f"   draft: {r['draft']}")

print("\nTelegram alerts to owner:")
for a in alerts:
    print("  ", a)

print("\nOwner approves M-103, edits M-104:")
bot.approve("M-103")
bot.approve("M-104", "Olá Ana! Cancelamentos com 48h de antecedência são reembolsados integralmente.")
print("\nSent log:")
for mid, c, t in bot.store.sent():
    print(f"   {mid} -> {c}: {t}")
