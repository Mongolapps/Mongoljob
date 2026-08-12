# Railway deployment checklist

1. Create a Railway service from this repository.
2. Add a persistent volume mounted at `/data`.
3. Add these variables:
   - `BOT_TOKEN`: the current token from BotFather
   - `AUTH_SECRET`: at least 32 random characters used to protect login codes
   - `ADMIN_ID`: the administrator's numeric Telegram ID
   - `CHANNEL_ID`: `@servigomgl` or the channel's numeric ID
   - `PREMIUM_CONTACT`: `bayanburd` without `@`
   - `DATABASE_PATH`: `/data/servigo.db`
   - `LOG_LEVEL`: `INFO`
   Never commit a real token or an environment file. Keep production secrets only
   in Railway variables. If a token was committed, revoke it with BotFather and
   replace the Railway value before deploying again.
4. Add the bot to the channel as an administrator with permission to post messages.
5. Keep exactly one Railway replica active. Stop Termux, VPS, and older Railway services using the same token.
6. Deploy and confirm the log contains `ServiGo started` and Uvicorn reports
   that the API is listening on Railway's assigned port.
7. Open `/health` on the Railway public domain and confirm the response status is `ok`.
8. In Telegram, test `/start`, seeker registration, business approval, job approval, channel publishing, and both sides of Match.

## Android configuration

1. Copy the active Railway public domain, including `https://` and without a
   trailing path.
2. In GitHub repository settings, add an Actions variable named
   `SERVIGO_API_URL` with that domain. Debug APK builds stop if this variable is
   missing or is not HTTPS.
3. For a Play Store release, create an upload keystore and add these GitHub
   Actions secrets:
   - `SERVIGO_KEYSTORE_BASE64`: the keystore file encoded as base64
   - `SERVIGO_KEYSTORE_PASSWORD`
   - `SERVIGO_KEY_ALIAS`
   - `SERVIGO_KEY_PASSWORD`
4. Run the `ServiGo Android release` workflow manually. It produces a signed
   `app-release.aab` artifact. Release builds deliberately fail when signing
   credentials are absent; the debug key is never used for release.

For a local Android build, run:

```bash
cd mobile
bash tool/prepare_android.sh
flutter pub get
flutter build apk --debug --dart-define=SERVIGO_API_URL=https://your-domain.up.railway.app
```

## Common crash messages

- `BOT_TOKEN тохируулаагүй`: the variable is missing.
- `BOT_TOKEN буруу форматтай`: the value is not a BotFather token.
- `ADMIN_ID-д ... numeric ID`: use digits only, without `@`.
- `Conflict: terminated by other getUpdates request`: another bot instance is polling with the same token.
- `Forbidden: bot is not a member of the channel chat`: add the bot to the channel and grant posting permission.
