"""Market Lab's stock-chart pop-up as a page of its own: http://127.0.0.1:8811/chart?sym=VMM

Run with Market Lab's own Python (its .venv: newer pandas reads its saved bars), which
launcher.py does for the reports app. Everything is Market Lab's own code, unchanged:
its HTTP handler answers the /api/... routes the pop-up calls (chart, quote, research
note, swing trades), and the page is its web/smart.html. The one addition is /chart,
which serves smart.html with a few lines that open the pop-up full-window for ?sym=.

Market Lab's background threads (live tape, sector map, news) are not started, so this
only fetches when a chart is open.
"""
import os
import sys
from http.server import ThreadingHTTPServer
from pathlib import Path

ML = Path(os.environ.get("MARKETLAB_DIR") or Path(__file__).resolve().parents[2] / "market-lab")
sys.path.insert(0, str(ML))
os.environ.setdefault("PYTHONUTF8", "1")

import app  # noqa: E402  (Market Lab's app.py; importing it starts nothing)

PORT = int(os.environ.get("MLCHART_PORT", "8811"))

# Before smart.html's own script: Market Lab's default dark theme (its saved choice lives on port 8810).
HEAD = """<script>try { if (localStorage.getItem("ml-theme") !== "light") document.documentElement.classList.add("dark"); } catch (e) {}</script>
<style>
  html,body{overflow:hidden}
  #modal{background:#07090d !important;padding:6px !important}
  #modal .box{width:100% !important;max-height:calc(100vh - 12px) !important}
  #mx{display:none !important}
</style>
"""

# After smart.html's script: open the pop-up for ?sym= with the swing trades shown, as Market Lab's
# Lab does (labShow), on the 5-minute chart. The Smart Money tape is not running here, so the
# header's "sector · bullish #n" line is filled from the research note instead.
TAIL = """<script>
closeChart = () => {};                       // the chart is the whole page: nothing to close back to
(function () {
  const sym = (new URLSearchParams(location.search).get("sym") || "").trim().toUpperCase();
  if (!sym) { document.body.innerHTML = "<p style='padding:20px;font-family:sans-serif'>No stock given: add ?sym=SYMBOL</p>"; return; }
  document.title = sym + " · Market Lab";
  let SUB = "";
  const fillSub = () => { const el = $("msub"); if (el && !el.textContent && SUB) el.textContent = SUB; };
  const _load = loadChart;
  loadChart = async function () { const r = await _load.apply(this, arguments); fillSub(); return r; };
  fetch("/api/research?sym=" + encodeURIComponent(sym)).then(r => r.json()).then(r => {
    if (!r || r.error) return;
    const name = v => (v && typeof v === "object") ? (v.name || "") : (v || "");
    SUB = [name(r.sector), name(r.industry)].filter(Boolean).join(" · ").toUpperCase();
    fillSub();
  }).catch(() => {});
  // Layers on at open: only Order block and VWAP. Fair value gaps, Structure,
  // Liquidity and Trades start off; the buttons switch any layer.
  Object.assign(LAY, {ob: true, vwap: true, fvg: false, structure: false, liquidity: false});
  labShow(sym, "candidate", "5m");
  // labShow turns Trades on; loadChart reads it only after its first fetch, so
  // switching it off here keeps trades off and tload() marks the button off.
  LAY.trades = false;
})();
</script>
"""


class Handler(app.Handler):
    def do_GET(self):
        if self.path.split("?", 1)[0] in ("/chart", "/chart/"):
            page = (ML / "web" / "smart.html").read_text(encoding="utf-8")
            page = page.replace("<head>", "<head>\n" + HEAD, 1)
            i = page.rfind("</body>")
            page = page[:i] + TAIL + page[i:] if i >= 0 else page + TAIL
            body = page.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        return super().do_GET()

    def log_message(self, *a):
        pass


class Server(ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, request, client_address):
        if isinstance(sys.exc_info()[1], (ConnectionError, TimeoutError)):
            return
        super().handle_error(request, client_address)


if __name__ == "__main__":
    print(f"Market Lab chart: http://127.0.0.1:{PORT}/chart?sym=RELIANCE", flush=True)
    Server(("127.0.0.1", PORT), Handler).serve_forever()
