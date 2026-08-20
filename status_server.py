"""
status_server.py -- run this ON Tim (the Pi): `python3 status_server.py`

A live status page for whatever's running on this machine. Unlike pi_roadmap.html /
roadmap.py (which are a hand-maintained plan you edit yourself), this one actually
checks each service every time the page loads -- is the process alive right now, yes
or no -- so it's real signal about the machine you're looking at, not a to-do list.

No new dependencies: everything here is Python's standard library, so it runs on the
Pi with nothing extra installed. Visit it from your phone or laptop on the same network
at:

    http://tim.local:8080
    (or http://<Tim's LAN IP>:8080 if .local mDNS doesn't resolve for you)

Add a new service to watch by adding one entry to SERVICES below -- name, a one-line
description, and a check function that returns (is_online: bool, detail: str).
"""

import json
import os
import socket
import subprocess
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("STATUS_PORT", "8080"))


def check_systemd_service(unit_name: str):
    """Generic check for anything managed by systemd -- this is what Pi-hole uses today,
    and what Jarvis will use too once its own systemd service exists."""
    try:
        result = subprocess.run(
            ["systemctl", "is-active", unit_name],
            capture_output=True, text=True, timeout=3,
        )
    except FileNotFoundError:
        return False, "systemctl not found (not running on a systemd Linux box)"
    except Exception as exc:
        return False, f"check failed: {exc}"

    state = result.stdout.strip()
    if state == "active":
        return True, "active"
    if state in ("inactive", "failed"):
        return False, f"{state} -- not installed or not started yet"
    if not state and result.stderr.strip():
        return False, f"systemctl error: {result.stderr.strip()}"
    return False, state or "unknown"


SERVICES = [
    {
        "id": "jarvis",
        "name": "Jarvis",
        "description": "Personal orchestrator + coding subagent (telegram_bot.py, via systemd)",
        "check": lambda: check_systemd_service("jarvis-telegram"),
        "link_path": None,  # no web UI -- it's Telegram-based
    },
    {
        "id": "pihole",
        "name": "Pi-hole",
        "description": "Network-wide ad/tracker blocking",
        "check": lambda: check_systemd_service("pihole-FTL"),
        "link_path": "/admin",  # Pi-hole's own dashboard, same host, default port 80
    },
]


def gather_status():
    services = []
    for svc in SERVICES:
        try:
            online, detail = svc["check"]()
        except Exception as exc:  # a broken check shouldn't take down the whole page
            online, detail = False, f"check crashed: {exc}"
        services.append({
            "id": svc["id"],
            "name": svc["name"],
            "description": svc["description"],
            "online": online,
            "detail": detail,
            "link_path": svc.get("link_path"),
        })
    return {
        "host": socket.gethostname(),
        "checked_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "services": services,
    }


PAGE_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{host} -- live status</title>
<style>
  :root {{
    --bg: #0b0f14; --panel: #121821; --border: #1f2937;
    --text: #e5e9f0; --muted: #8b96a5; --on: #34d399; --off: #f87171;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    background: radial-gradient(circle at 20% -10%, #16202b 0%, var(--bg) 45%);
    color: var(--text); min-height: 100vh; padding: 40px 20px 80px;
  }}
  .wrap {{ max-width: 680px; margin: 0 auto; }}
  h1 {{ font-size: 1.6rem; margin: 0 0 4px; }}
  .sub {{ color: var(--muted); font-size: 0.85rem; margin: 0 0 28px; }}
  .card {{
    background: var(--panel); border: 1px solid var(--border); border-radius: 12px;
    padding: 16px 18px; margin-bottom: 10px; display: flex; align-items: flex-start; gap: 14px;
  }}
  .dot {{ width: 11px; height: 11px; border-radius: 50%; margin-top: 5px; flex-shrink: 0; }}
  .dot.on {{ background: var(--on); box-shadow: 0 0 8px rgba(52,211,153,0.6); }}
  .dot.off {{ background: var(--off); box-shadow: 0 0 8px rgba(248,113,113,0.5); }}
  .name-row {{ display: flex; justify-content: space-between; align-items: center; gap: 10px; }}
  .name {{ font-weight: 600; }}
  .state {{ font-size: 0.72rem; text-transform: uppercase; letter-spacing: 0.05em; font-weight: 700; }}
  .state.on {{ color: var(--on); }} .state.off {{ color: var(--off); }}
  .desc {{ color: var(--muted); font-size: 0.85rem; margin-top: 3px; }}
  .detail {{ color: #a9b4c2; font-size: 0.78rem; margin-top: 6px; font-family: ui-monospace, monospace; }}
  .open-link {{
    display: inline-block; margin-top: 8px; font-size: 0.78rem; font-weight: 600;
    color: var(--accent, #5eead4); text-decoration: none;
  }}
  .open-link:hover {{ text-decoration: underline; }}
  .footer {{ color: var(--muted); font-size: 0.75rem; margin-top: 24px; }}
</style>
</head>
<body>
<div class="wrap">
  <h1>{host}</h1>
  <p class="sub">Live status &middot; checked at {checked_at} &middot; refreshes every 5s</p>
  <div id="services"></div>
  <p class="footer">Add a service by editing SERVICES in status_server.py.</p>
</div>
<script>
  function render(data) {{
    document.querySelector('.sub').textContent =
      'Live status \\u00b7 checked at ' + data.checked_at + ' \\u00b7 refreshes every 5s';
    const container = document.getElementById('services');
    container.innerHTML = '';
    data.services.forEach(s => {{
      const cls = s.online ? 'on' : 'off';
      const card = document.createElement('div');
      card.className = 'card';
      // Build the link from the CURRENT page's hostname (whatever you typed to get
      // here -- tim.local or a raw IP both work) so it's never hardcoded to one name.
      const link = s.link_path
        ? `<a class="open-link" href="${{location.protocol}}//${{location.hostname}}${{s.link_path}}" target="_blank" rel="noopener">Open ${{s.name}} &rarr;</a>`
        : '';
      card.innerHTML = `
        <div class="dot ${{cls}}"></div>
        <div style="flex:1">
          <div class="name-row">
            <div class="name">${{s.name}}</div>
            <div class="state ${{cls}}">${{s.online ? 'Online' : 'Offline'}}</div>
          </div>
          <div class="desc">${{s.description}}</div>
          <div class="detail">${{s.detail}}</div>
          ${{link}}
        </div>`;
      container.appendChild(card);
    }});
  }}
  async function poll() {{
    try {{
      const res = await fetch('/status.json');
      render(await res.json());
    }} catch (e) {{ /* server restarting or network hiccup -- just try again next tick */ }}
  }}
  poll();
  setInterval(poll, 5000);
</script>
</body>
</html>
"""


class StatusHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass  # keep the terminal quiet -- default logging prints every single poll

    def do_GET(self):
        if self.path == "/status.json":
            payload = json.dumps(gather_status()).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            return

        # Anything else (just "/" in practice) -> the page shell.
        status = gather_status()
        html = PAGE_TEMPLATE.format(host=status["host"], checked_at=status["checked_at"]).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(html)))
        self.end_headers()
        self.wfile.write(html)


def main():
    server = ThreadingHTTPServer(("0.0.0.0", PORT), StatusHandler)
    print(f"Status page up at http://{socket.gethostname()}.local:{PORT}  (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nbye.")


if __name__ == "__main__":
    main()
