# viewer — the public, password-protected copy

A fully static viewer for the log. The browser downloads an **encrypted** SQLite
file, decrypts it locally with WebCrypto, and queries it in memory with
[sql.js](https://sql.js.org/). No server, no backend, no third-party requests.

Published by GitHub Pages from this folder — see
[`.github/workflows/pages.yml`](../.github/workflows/pages.yml).

## What is in here

```
index.html          entry point (password screen + app)
css/                styles
js/crypto.js        password -> key derivation -> decryption
js/app.js           sql.js setup, search / filter / render
vendor/             sql.js and marked, self-hosted (no CDN)
data/log.enc        the encrypted database - the only data file
```

**Do not put a plaintext database in here.** `.gitignore` in this folder
excludes `*.db`, and the whole point is that only the ciphertext is published.

## How it is built and published

Nothing in this folder is edited by the publish step except `data/log.enc`.
The pipeline lives one level up:

```powershell
cd ..
publish.bat                 # checkpoint, encrypt, commit, push
publish.bat -DryRun         # encrypt only, commit nothing
```

`tools/publish.ps1` writes `viewer/data/log.enc` from `data/personal_log.db`,
then commits and pushes that single file. The workflow above then deploys this
folder. See [`docs/08-operations.md`](../docs/08-operations.md) for the full
procedure, and for changing the password.

## The format, and why it must not drift

`js/crypto.js` here and `tools/encrypt.py` one level up are two halves of one
hand-written wire format:

| Offset | Bytes | Content |
|---|---|---|
| 0–4 | 5 | magic `PLOG1` |
| 5–20 | 16 | salt, fresh random per publish |
| 21–32 | 12 | IV, fresh random per publish |
| 33– | n | AES-256-GCM ciphertext || tag |

Key: PBKDF2-HMAC-SHA256, 200 000 iterations, 256-bit.

Change either side and you must change the other in the same commit. To check
the result without opening a browser:

```powershell
node ..\tools\verify_blob.js data\log.enc "<password>"
```

## Local testing

Static pages cannot `fetch` over `file://`, so serve the folder:

```powershell
python -m http.server 8080
# open http://localhost:8080
```

## Security

- The committed blob is encrypted; the repository is public, the data is not.
- Decryption happens in memory. 200 000 PBKDF2 iterations is the only cost per
  password guess, so **password strength is the whole boundary**.
- `robots.txt` keeps the site out of search engines; that is politeness, not
  protection.

## License

MIT — see [`LICENSE`](LICENSE).
