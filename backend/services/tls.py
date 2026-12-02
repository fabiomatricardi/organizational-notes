"""
Shared TLS settings for outbound HTTPS calls.

Both the LLM client and the Telegram poller go out through whatever proxy the
corporate network installs. SSL inspection swaps the certificate chain, so both
must honour the same switch (Settings -> LLM Configuration -> SSL Settings).
Having one function for it keeps the two clients from drifting apart: Telegram
once ignored the switch and failed with CERTIFICATE_VERIFY_FAILED even though
the LLM calls worked.
"""
from backend.services.config import load_config


def verify_option():
    """Value for httpx's ``verify=`` argument: False, a CA bundle path, or True."""
    config = load_config()
    llm = config.get("llm") or {}

    if not llm.get("verify_ssl", True):
        return False

    ca_bundle = (llm.get("ca_bundle") or "").strip()
    return ca_bundle or True
