/**
 * Telegram Bot API proxy — a Cloudflare Worker.
 *
 * For networks whose web filter blocks api.telegram.org. It forwards
 *
 *   https://<worker>/p/<secret>/bot<token>/getMe
 *
 * to
 *
 *   https://api.telegram.org/bot<token>/getMe
 *
 * and streams the answer straight back, so the app needs no code changes
 * beyond Settings -> Telegram Capture -> Bot API root.
 *
 * Only /bot... and /file/bot... paths are forwarded, so this is not an open
 * proxy. Every request must carry the secret or it gets 403.
 *
 * Configure one Worker variable, PROXY_SECRET (a long random string), then
 * deploy. See README.md next to this file.
 */

const UPSTREAM = "https://api.telegram.org";

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const parts = url.pathname.split("/").filter(Boolean);

    // Expect /p/<secret>/<telegram path>
    if (parts[0] !== "p" || parts.length < 2) {
      return new Response("not found", { status: 404 });
    }
    if (!env.PROXY_SECRET || parts[1] !== env.PROXY_SECRET) {
      return new Response("forbidden", { status: 403 });
    }

    const rest = parts.slice(2).join("/");

    // bot<id>:<token>/<method>...   or   file/bot<id>:<token>/<path>
    if (!/^(bot[^/]+|file\/bot[^/]+)\//.test(rest)) {
      return new Response("bad path", { status: 400 });
    }

    const upstream = new URL(`${UPSTREAM}/${rest}`);
    upstream.search = url.search;

    // `new Request(url, request)` copies method, headers and body.
    return fetch(new Request(upstream.toString(), request));
  },
};
