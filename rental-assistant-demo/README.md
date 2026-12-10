# AI Car Rental Assistant: demo

Small, runnable proof of the core safety logic for a 24/7 rental messaging assistant.
Simulated data only. No API key or network needed (set `OPENAI_API_KEY` to draft with OpenAI).

## What it shows
- **No duplicates**: every platform message ID is claimed in SQLite before anything is sent.
- **Safe vs sensitive**: pickup, return and welcome replies auto-send; damage, refund and payment go to the owner (Telegram in production) to Approve / Edit / Reject.
- **Reservation check**: a message that doesn't match its reservation is escalated, never answered.
- **Language detection** and **returning-customer recognition**.

## Run
```
python run_demo.py
python -m pytest -q
```

## Production plan
Playwright reads/sends on the rental platform (authorized access only), OpenAI drafts and translates,
python-telegram-bot handles approvals, a watchdog restarts the service on Windows, and a small local
dashboard edits instructions and vehicles. All keys and accounts stay with the owner.

Tom (Yang Wu) · github.com/yiyi218218-crypto
