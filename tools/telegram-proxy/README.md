# Telegram Bot API proxy

A Cloudflare Worker that forwards `api.telegram.org` so the desktop app can
reach Telegram on a network whose web filter blocks that hostname.

**When you need it:** *Test bot* returns

```
Zscaler/6.2 answered HTTP 403 for https://api.telegram.org instead of Telegram
-- the corporate proxy is probably blocking it
```

while `web.telegram.org` opens fine in a browser. The app fix is an allowlist
request to IT; this is the workaround when that is not possible.

## Deploy (dashboard, about 5 minutes)

1. Create a free account at <https://dash.cloudflare.com> → **Workers & Pages**
   → **Create** → **Worker**.
2. Name it `telegram-bot-proxy` and deploy the default "Hello World" once.
3. **Edit code** → replace everything with the contents of
   [`worker.js`](worker.js) → **Deploy**.
4. **Settings → Variables and Secrets → Add**:
   - Name: `PROXY_SECRET`
   - Value: a long random string, e.g. from
     ```powershell
     [Convert]::ToHexString([Security.Cryptography.RandomNumberGenerator]::GetBytes(24)).ToLower()
     ```
   - Type: **Secret** (or plain text — it is not a credential to Telegram, only
     a door key for the Worker).
5. Copy the Worker URL from the overview page, e.g.
   `https://telegram-bot-proxy.<your-subdomain>.workers.dev`.

Your base URL is that URL plus `/p/<your secret>`:

```
https://telegram-bot-proxy.<your-subdomain>.workers.dev/p/3f9c1e...
```

Paste it into **Settings → Telegram Capture → Bot API root**, save, then
**Test bot**.

## Deploy (wrangler)

```powershell
cd tools\telegram-proxy
npx wrangler login
npx wrangler deploy
npx wrangler secret put PROXY_SECRET
```

`wrangler` prints the Worker URL; add `/p/<secret>` as above.

## Check it without the app

```powershell
curl.exe "https://<worker>/p/<secret>/bot<token>/getMe"
```

Expect Telegram's JSON with `"ok":true` and your bot's username. Then the same
with a bad path (`/p/<secret>/anything`) should return `bad path` — that is the
path filter refusing to be a general proxy.

## Notes

- **The Worker sees the bot token**, because Telegram puts it in the URL path.
  It is your own Cloudflare account, and the Worker forwards rather than stores.
- The secret is what stops a stranger from using your Worker: without it every
  request is `403`. Rotate it by changing the variable and the app setting.
- Free plan: 100 000 requests/day. Long polling at 25 s is roughly
  **3 500 requests/day**, so there is plenty of headroom.
- Latency: one extra hop. The 25 s long poll passes through unchanged;
  Cloudflare's edge timeout is well above that.
- Photos are streamed through, not buffered, so whiteboard images arrive at the
  same size and bytes as from Telegram directly.
