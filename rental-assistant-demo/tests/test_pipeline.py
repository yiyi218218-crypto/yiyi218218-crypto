import json, os
os.environ.pop("OPENAI_API_KEY", None)
from assistant.pipeline import Assistant
from assistant.store import Store

DATA = json.load(open(os.path.join(os.path.dirname(__file__), "..", "data", "sample_data.json"), encoding="utf-8"))


def make():
    out, alerts = [], []
    bot = Assistant(Store(), DATA["reservations"], DATA["past_rentals"],
                    lambda c, t: out.append((c, t)), alerts.append)
    return bot, out, alerts


def by_id(msg_id):
    return next(m for m in DATA["messages"] if m["id"] == msg_id)


def test_duplicate_event_is_never_sent_twice():
    bot, out, _ = make()
    assert bot.handle(by_id("M-101"))["action"] == "AUTO_SENT"
    assert bot.handle(by_id("M-101"))["action"] == "DUPLICATE_BLOCKED"
    assert len(out) == 1


def test_sensitive_messages_wait_for_owner():
    bot, out, alerts = make()
    for mid in ("M-103", "M-104"):
        assert bot.handle(by_id(mid))["action"] == "NEEDS_APPROVAL"
    assert out == [] and len(alerts) == 2


def test_language_and_returning_customer():
    bot, _, _ = make()
    assert bot.handle(by_id("M-102"))["lang"] == "ja"
    r = bot.handle(by_id("M-101"))
    assert r["returning"] and r["draft"].startswith("Welcome back")


def test_mismatched_reservation_escalates():
    bot, out, alerts = make()
    msg = {"id": "M-999", "customer": "Eve", "reservation": "R-5521", "text": "pickup time?"}
    assert bot.handle(msg)["action"] == "ESCALATED_NO_RESERVATION"
    assert out == [] and alerts


def test_edit_and_reject_flow():
    bot, out, _ = make()
    bot.handle(by_id("M-103")); bot.handle(by_id("M-104"))
    assert bot.approve("M-104", "edited text")
    bot.reject("M-103")
    assert out == [("Ana Souza", "edited text")]
    assert bot.store.pending() == []
    assert not bot.approve("M-103")
