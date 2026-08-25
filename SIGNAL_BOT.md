# PRO SIGNALS VIP Bot

This branch keeps the existing ServiGo source files but deploys a separate Telegram
signal bot runtime. The production `main` branch is not replaced until this branch
is tested and intentionally promoted.

## Included flow

- ExpertOption referral button: `https://expertoption-track.com/149423508`
- User submits ExpertOption account ID and registration screenshot
- Admin manually approves or rejects the request
- Approved user receives a one-person, expiring private-channel invite
- Admin selects asset, 1–5 minute duration, then BUY or SELL
- Asset and duration are posted before the direction signal
- The VIP channel is limited to exactly 3 signals per Mongolia calendar day
- WIN/LOSE requires a screenshot before the result can be published
- Daily and all-time accuracy are calculated from resolved signals

## Bot commands

- `/start` — referral signup and VIP verification
- `/admin` — signal controls, VIP requests, statistics and public promo
- `/cancel` — cancel the current account/proof or result flow

## Telegram setup

The bot must be an administrator in both channels.

- Public channel: permission to post messages
- VIP private channel: permission to post/edit messages and invite users
- Use the private channel numeric ID for `VIP_CHANNEL_ID`

## Railway setup

1. Deploy this branch as a new Railway service first. Do not point the active
   ServiGo service at this branch during testing.
2. Copy variables from `.env.signal.example` into Railway Variables.
3. Attach a persistent volume at `/data`.
4. Keep `SIGNAL_DATABASE_PATH=/data/signal_bot.db`.
5. Railway starts `python signal_service.py` and checks `/health`.
6. Use only one polling service for a given `BOT_TOKEN`.

## Verification limitation

This MVP cannot infer a completed registration from a referral-link click alone.
It stores the user's screenshot and account ID for an admin to compare with the
affiliate dashboard. Automatic approval requires a supported affiliate API or a
documented per-user SubID mechanism.

## Local test

```bash
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python -m unittest discover -s tests -v
```
