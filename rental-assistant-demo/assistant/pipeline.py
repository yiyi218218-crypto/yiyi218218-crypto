"""Core pipeline: dedup -> match reservation -> detect -> classify -> draft -> send or queue."""
from .drafter import SAFE, classify, detect_language, draft_reply


class Assistant:
    def __init__(self, store, reservations, past_rentals, send_fn, notify_fn):
        self.store = store
        self.res = {r["id"]: r for r in reservations}
        self.past = past_rentals
        self.send = send_fn        # platform send (browser automation in production)
        self.notify = notify_fn    # Telegram to owner in production

    def handle(self, msg):
        if not self.store.claim(msg["id"]):
            return {"id": msg["id"], "action": "DUPLICATE_BLOCKED"}
        res = self.res.get(msg.get("reservation"))
        if res is None or res["customer"] != msg["customer"]:
            self.notify(f"[{msg['id']}] No matching reservation, needs you.")
            return {"id": msg["id"], "action": "ESCALATED_NO_RESERVATION"}
        lang = detect_language(msg["text"])
        category = classify(msg["text"])
        returning = self.past.get(msg["customer"], 0) > 0
        draft = draft_reply(category, lang, msg["customer"], res, returning)
        if category in SAFE:
            self.send(msg["customer"], draft)
            self.store.log_sent(msg["id"], msg["customer"], draft)
            action = "AUTO_SENT"
        else:
            self.store.enqueue(msg["id"], msg["customer"], category, draft)
            self.notify(f"[{msg['id']}] {category} from {msg['customer']}: approve / edit / reject?")
            action = "NEEDS_APPROVAL"
        return {"id": msg["id"], "lang": lang, "category": category,
                "returning": returning, "action": action, "draft": draft}

    def approve(self, msg_id, edited_text=None):
        for mid, customer, _cat, draft in self.store.pending():
            if mid == msg_id:
                text = edited_text or draft
                self.send(customer, text)
                self.store.log_sent(mid, customer, text)
                self.store.resolve(mid, "edited" if edited_text else "approved")
                return True
        return False

    def reject(self, msg_id):
        self.store.resolve(msg_id, "rejected")
