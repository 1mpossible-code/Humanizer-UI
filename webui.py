#!/usr/bin/env python3
import json
import os
import subprocess
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


SCRIPT_PATH = os.environ.get("HUMANIZE_SCRIPT", "./humanize.sh")
HOST = os.environ.get("HUMANIZE_HOST", "127.0.0.1")
PORT = int(os.environ.get("HUMANIZE_PORT", "8080"))
TIMEOUT_S = int(os.environ.get("HUMANIZE_TIMEOUT", "90"))
MAX_INPUT_CHARS = 1800


INDEX_HTML = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Humanizer Web UI</title>
  <style>
    :root {
      --bg: #f3efe8;
      --panel: #fffdf9;
      --text: #1a1917;
      --muted: #5f5a52;
      --line: #d9d0c3;
      --accent: #0e6b66;
      --accent-strong: #0a4d49;
      --ok: #1c7f4a;
      --err: #b03d2f;
      --shadow: 0 16px 45px rgba(36, 27, 19, 0.12);
    }

    * { box-sizing: border-box; }
    html, body { margin: 0; padding: 0; }
    body {
      min-height: 100vh;
      font-family: "Palatino Linotype", "Book Antiqua", Palatino, serif;
      color: var(--text);
      background:
        radial-gradient(circle at 0% 0%, #f7efe4 0%, transparent 46%),
        radial-gradient(circle at 100% 0%, #e2f1ef 0%, transparent 44%),
        radial-gradient(circle at 50% 110%, #efe7dc 0%, transparent 48%),
        var(--bg);
      padding: 24px;
    }

    .app {
      max-width: 920px;
      margin: 0 auto;
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 18px;
      box-shadow: var(--shadow);
      overflow: hidden;
    }

    .header {
      padding: 22px 24px;
      border-bottom: 1px solid var(--line);
      background: linear-gradient(180deg, rgba(14, 107, 102, 0.12), rgba(14, 107, 102, 0.02));
    }

    h1 {
      margin: 0;
      font-size: 28px;
      line-height: 1.2;
    }

    .subtitle {
      margin-top: 7px;
      color: var(--muted);
      font-size: 15px;
    }

    .content {
      padding: 20px 24px 26px;
      display: grid;
      gap: 18px;
    }

    label {
      font-weight: 600;
      display: inline-block;
      margin-bottom: 8px;
    }

    textarea {
      width: 100%;
      min-height: 180px;
      resize: vertical;
      border: 1px solid var(--line);
      border-radius: 12px;
      padding: 13px;
      font-size: 16px;
      line-height: 1.5;
      color: var(--text);
      background: #fffefa;
    }

    textarea:focus {
      outline: 2px solid rgba(21, 94, 99, 0.35);
      border-color: var(--accent);
    }

    .input-meta {
      margin-top: 6px;
      display: flex;
      justify-content: flex-end;
      font-size: 13px;
      color: var(--muted);
    }

    .input-meta.warn {
      color: #9a5a10;
      font-weight: 600;
    }

    .actions {
      display: flex;
      align-items: center;
      gap: 12px;
      flex-wrap: wrap;
      justify-content: space-between;
    }

    button {
      border: 0;
      border-radius: 999px;
      padding: 10px 18px;
      font-size: 15px;
      font-weight: 700;
      cursor: pointer;
      color: #fff;
      background: var(--accent);
      transition: background 120ms ease, transform 120ms ease;
    }

    button:hover { background: var(--accent-strong); transform: translateY(-1px); }
    button:disabled { opacity: 0.7; cursor: progress; }

    .status { color: var(--muted); font-size: 14px; }
    .status.ok { color: var(--ok); }
    .status.err { color: var(--err); }

    .card {
      border: 1px solid var(--line);
      border-radius: 14px;
      background: linear-gradient(180deg, #ffffff, #fffcf6);
      padding: 14px;
      display: grid;
      gap: 10px;
      min-height: 220px;
    }

    .card h2 {
      margin: 0;
      font-size: 15px;
      color: var(--muted);
      font-weight: 700;
      letter-spacing: 0.2px;
      text-transform: uppercase;
    }

    .out {
      white-space: pre-wrap;
      word-break: break-word;
      line-height: 1.5;
      font-size: 16px;
      min-height: 145px;
    }

    .copy {
      justify-self: start;
      background: #34434f;
      font-size: 13px;
      padding: 7px 12px;
    }

    .copy:hover { background: #1f282f; }

    @media (max-width: 840px) {
      body { padding: 12px; }
      h1 { font-size: 24px; }
      .actions { justify-content: flex-start; }
    }
  </style>
</head>
<body>
  <main class="app">
    <section class="header">
      <h1>Humanizer</h1>
      <div class="subtitle">Paste your input and get a polished humanized version in one click.</div>
    </section>

    <section class="content">
      <div>
        <label for="inputText">Input text (max 1800 chars)</label>
        <textarea id="inputText" placeholder="Paste text here..." maxlength="1800"></textarea>
        <div id="charCount" class="input-meta">0 / 1800</div>
      </div>

      <div class="actions">
        <button id="runBtn">Humanize</button>
        <span id="status" class="status">Ready.</span>
      </div>

      <article class="card">
        <h2>Humanized message</h2>
        <div id="out1" class="out"></div>
        <button class="copy" id="copy1">Copy result</button>
      </article>
    </section>
  </main>

  <script>
    const runBtn = document.getElementById("runBtn");
    const input = document.getElementById("inputText");
    const out1 = document.getElementById("out1");
    const status = document.getElementById("status");
    const charCount = document.getElementById("charCount");
    const maxChars = 1800;

    const setStatus = (text, kind = "") => {
      status.textContent = text;
      status.className = kind ? `status ${kind}` : "status";
    };

    const updateCharCount = () => {
      const len = input.value.length;
      charCount.textContent = `${len} / ${maxChars}`;
      charCount.className = len >= maxChars * 0.9 ? "input-meta warn" : "input-meta";
    };

    async function runHumanize() {
      const text = input.value.trim();
      if (!text) {
        setStatus("Input is empty.", "err");
        return;
      }
      if (text.length > maxChars) {
        setStatus(`Input is too long (${text.length}/${maxChars}).`, "err");
        return;
      }

      runBtn.disabled = true;
      setStatus("Running...", "");

      try {
        const res = await fetch("/api/humanize", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ text })
        });

        const data = await res.json();
        out1.textContent = data.message || "";

        if (data.error && String(data.error).toLowerCase() !== "no") {
          setStatus(`Error: ${data.error}`, "err");
        } else {
          setStatus("Done.", "ok");
        }
      } catch (err) {
        setStatus(`Request failed: ${err.message}`, "err");
      } finally {
        runBtn.disabled = false;
      }
    }

    async function copyFrom(el, label) {
      const value = (el.textContent || "").trim();
      if (!value) {
        setStatus(`No ${label} text to copy.`, "err");
        return;
      }
      try {
        await navigator.clipboard.writeText(value);
        setStatus(`${label} copied.`, "ok");
      } catch {
        setStatus("Clipboard blocked by browser.", "err");
      }
    }

    runBtn.addEventListener("click", runHumanize);
    input.addEventListener("input", updateCharCount);
    input.addEventListener("keydown", (e) => {
      if ((e.metaKey || e.ctrlKey) && e.key === "Enter") {
        runHumanize();
      }
    });
    document.getElementById("copy1").addEventListener("click", () => copyFrom(out1, "result"));
    updateCharCount();
  </script>
</body>
</html>
"""


def run_humanize(text: str) -> dict:
    try:
        proc = subprocess.run(
            [SCRIPT_PATH, text],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=TIMEOUT_S,
            check=False,
        )
    except FileNotFoundError:
        return {
            "message": "",
            "error": f"Script not found: {SCRIPT_PATH}",
        }
    except subprocess.TimeoutExpired:
        return {"message": "", "error": f"Timeout after {TIMEOUT_S}s"}
    except Exception as exc:
        return {"message": "", "error": f"Failed to run script: {exc}"}

    out = (proc.stdout or "").strip()
    err = (proc.stderr or "").strip()

    if not out:
        msg = "No output from script."
        if err:
            msg += f" stderr: {err}"
        return {"message": "", "error": msg}

    json_text = out
    if not (json_text.startswith("{") and json_text.endswith("}")):
        start = out.find("{")
        end = out.rfind("}")
        if start != -1 and end != -1 and end > start:
            json_text = out[start : end + 1]

    try:
        data = json.loads(json_text)
        return {
            "message": str(data.get("message", "")),
            "error": str(data.get("error", "")),
        }
    except Exception:
        return {"message": "", "error": "Could not parse JSON output."}


class Handler(BaseHTTPRequestHandler):
    def _send_json(self, payload: dict, status: int = 200):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            body = INDEX_HTML.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if self.path == "/health":
            self._send_json({"ok": True, "script": SCRIPT_PATH})
            return

        self._send_json({"error": "Not found"}, status=404)

    def do_POST(self):
        if self.path != "/api/humanize":
            self._send_json({"error": "Not found"}, status=404)
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self._send_json({"error": "Invalid Content-Length"}, status=400)
            return

        raw = self.rfile.read(length)
        try:
            data = json.loads(raw.decode("utf-8"))
        except Exception:
            self._send_json({"error": "Invalid JSON body"}, status=400)
            return

        text = str(data.get("text", "")).strip()
        if not text:
            self._send_json({"error": "'text' is required"}, status=400)
            return
        if len(text) > MAX_INPUT_CHARS:
            self._send_json(
                {"error": f"Input exceeds {MAX_INPUT_CHARS} characters"}, status=400
            )
            return

        self._send_json(run_humanize(text))

    def log_message(self, format, *args):
        return


def main():
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"Humanizer Web UI running: http://{HOST}:{PORT}")
    print(f"Using script: {SCRIPT_PATH}")
    server.serve_forever()


if __name__ == "__main__":
    main()
