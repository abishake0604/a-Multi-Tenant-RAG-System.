# Connect the bot to WhatsApp and Instagram

```text
Customer -> WhatsApp / Instagram -> Meta -> POST /webhooks/meta
         -> which company owns this number? -> RAG answer -> Meta -> Customer
```

One webhook serves both channels and all companies. Each WhatsApp number or Instagram
account is linked to one company, and only that company's documents answer it.

## 1. Get the bot answering locally

Finish the README setup first (MySQL, `.env`, embedding model, admin account), then:

```bash
uv run alembic upgrade head
uv run python manage.py create-company "My Shop"          # prints the company_id
uv run python manage.py upload <company_id> policy.pdf
uv run python manage.py ask <company_id> "Can I return a product after 10 days?"
```

Continue only when `ask` gives a good answer.

## 2. Add the settings

Print a verify token and an encryption key, and add both lines to `.env`:

```bash
uv run python -c "import secrets; from cryptography.fernet import Fernet; print('META_VERIFY_TOKEN=' + secrets.token_hex(16)); print('CHANNEL_ENCRYPTION_KEY=' + Fernet.generate_key().decode())"
```

`META_APP_SECRET` and `INSTAGRAM_APP_SECRET` come from Meta in the steps below. Restart the
backend after every change to `.env`.

## 3. Give the backend a public HTTPS address

Meta cannot reach `localhost`, so use a tunnel while testing. Install
[cloudflared](https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/)
and run these in two terminals:

```bash
uv run uvicorn app.main:app --port 8000
cloudflared tunnel --url http://localhost:8000
```

Your callback URL is `https://<name>.trycloudflare.com/webhooks/meta`. The name changes each
time cloudflared restarts; when it does, update the callback URL in Meta. The tunnel exposes
the whole API, so stop it when you are not testing.

## 4. WhatsApp

1. Open <https://developers.facebook.com/apps>, click **Create App** and choose
   **Connect with customers through WhatsApp**. Pick or create a business portfolio.
2. Copy **App settings > Basic > App secret** to `META_APP_SECRET` and restart the backend.
3. Open **API Setup**. Meta gives you a free test number. Copy its **Phone number ID** and the
   **WhatsApp Business (Messaging) account ID**.
4. Add your own WhatsApp number under **To**, confirm the code, and click **Send message**.
   The test message should arrive on your phone.
5. Click **Generate access token** and connect the number (paste the token when asked):

   ```bash
   uv run python manage.py connect-whatsapp <company_id> <phone_number_id> <business_account_id>
   ```

6. Open **Configuration**. Enter the callback URL and your `META_VERIFY_TOKEN`, click
   **Verify and save**, then subscribe to the **messages** field.
7. On your phone, reply to the test number with a question about your document.

The token from step 5 expires quickly. For longer tests create a system user in Meta
Business Settings with the `business_management`, `whatsapp_business_messaging` and
`whatsapp_business_management` permissions, generate a 60-day token, and run
`connect-whatsapp` again.

## 5. Instagram

You need an Instagram **professional** account (Business or Creator) for the bot and a second
account to send messages from.

1. In the Meta app, add the use case **Manage messaging and content on Instagram**, then open
   **API setup with Instagram login**.
2. Copy the **Instagram app secret** to `INSTAGRAM_APP_SECRET` and restart the backend. It is
   different from the Meta app secret.
3. Click **Add all required permissions**. Under **Generate access tokens**, add the bot's
   account and copy its token (valid for 60 days).
4. Connect the account:

   ```bash
   uv run python manage.py connect-instagram <company_id>
   ```

5. Under **Configure webhooks**, enter the same callback URL and verify token, then subscribe
   to **messages**.
6. Give the second account a role on the app (**App roles**) and accept the invitation.
7. **Publish** the app. Instagram sends webhooks only to published apps, and publishing asks
   for a privacy policy URL.
8. From the second account, send the bot's account a direct message.

Meta requires App Review (Advanced Access) before the bot can serve accounts you do not own
or manage.

## Troubleshooting

Errors are written to `logs/api_errors.log`.

| Symptom | Check |
| --- | --- |
| **Verify and save** fails | Backend and tunnel are running; the verify token matches `.env`; the backend was restarted |
| No request reaches the backend | The **messages** field is subscribed; the callback URL is current; the app is published |
| `403` / "invalid signature" | `META_APP_SECRET` (WhatsApp) or `INSTAGRAM_APP_SECRET` (Instagram) is wrong |
| "No company is connected" | Run the `connect-...` command with the account ID shown in the log |
| "Meta rejected the request (401)" | The token expired; generate a new one and connect again |
| WhatsApp error about the recipient | Your phone number is not in the test number's **To** list |
| "I don't have enough information" | Expected for questions the documents do not cover, including "hi" |

## Limits

- Only text is answered. Photos, voice notes and files get a short notice.
- The bot does not remember earlier messages; each question is answered on its own.
- Replies are allowed for 24 hours after the customer's last message.
- A message being answered while the server stops is lost.
