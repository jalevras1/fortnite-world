#!/usr/bin/env bash
# Run from an interactive Codespace terminal: source tools/connect-uefn.sh
# Use a personal Codespaces secret scoped to this repository. No terminal key entry.
fortnite_connect() {
  if ! command -v codex >/dev/null || ! command -v python3 >/dev/null; then
    echo "Codex and Python 3 must already be installed."; return 1
  fi
  if [[ -z "${UEFNMCP_KEY:-}" ]]; then
    echo "UEFNMCP_KEY is missing. Add it at https://github.com/settings/codespaces and stop/restart this Codespace."; return 1
  fi
  if [[ "$UEFNMCP_KEY" != uefn_sk_* ]]; then
    echo "Key format not recognized. Check your Codespaces secret, then restart."; return 1
  fi
  export UEFNMCP_KEY
  # Test authenticated tool discovery before changing existing Codex config.
  python3 - <<'PY'
import os, sys, json, urllib.request, urllib.error
URL = "https://uefnmcp.com/mcp"
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None
opener = urllib.request.build_opener(NoRedirect())
headers = {"Authorization": "Bearer " + os.environ["UEFNMCP_KEY"],
           "Content-Type": "application/json", "Accept": "application/json, text/event-stream",
           "User-Agent": "fortnite-world-connection-check/1.1"}
stage = "initialize"
def call(method, params, request_id=None):
    global stage
    stage = method
    body = {"jsonrpc":"2.0","method":method,"params":params}
    if request_id is not None: body["id"] = request_id
    req = urllib.request.Request(URL, json.dumps(body).encode(), headers, method="POST")
    with opener.open(req, timeout=25) as res:
        session = res.headers.get("Mcp-Session-Id")
        if session: headers["Mcp-Session-Id"] = session
        if request_id is None: return {}
        if "text/event-stream" in res.headers.get("Content-Type",""):
            for line in res:
                if line.startswith(b"data:"):
                    msg = json.loads(line[5:])
                    if msg.get("id") == request_id: return msg
            raise RuntimeError("No matching MCP response")
        return json.load(res)
def result(response):
    if "error" in response or "result" not in response: raise RuntimeError("MCP request rejected")
    return response["result"]
try:
    init = result(call("initialize", {"protocolVersion":"2025-03-26","capabilities":{},"clientInfo":{"name":"fortnite-world-connection-check","version":"1.0"}},1))
    headers["MCP-Protocol-Version"] = init["protocolVersion"]
    call("notifications/initialized", {})
    tools = result(call("tools/list", {}, 2)).get("tools", [])
    if not tools: raise RuntimeError("No tools returned")
    print("UEFN MCP AUTHENTICATED: discovered",len(tools),"tools on first page.")
    print("This checks cloud tool discovery, NOT live editor access.")
except urllib.error.HTTPError as e:
    print("UEFN MCP connection failed at", stage, ": HTTP", e.code)
    if e.code == 403:
        raw = e.read(16384).lower()
        if b"1010" in raw or b"browser signature" in raw or b"browser_signature_banned" in raw:
            print("Cloudflare client integrity rejection; service operator support is needed if this persists.")
        elif b"insufficient_scope" in raw:
            print("Server reports insufficient key permissions.")
        elif b"invalid_token" in raw:
            print("Server reports invalid token.")
        elif b"cloudflare" in raw or e.headers.get("CF-Mitigated"):
            print("Cloudflare returned the denial; service operator must confirm the reason.")
        else:
            print("Access refused; server did not provide a recognized reason.")
        print("Support: https://uefnmcp.com/support")
    ray = e.headers.get("CF-Ray", "")
    if ray and all(c.isalnum() or c == "-" for c in ray): print("Support request reference:", ray)
    sys.exit(1)
except Exception as e:
    print("UEFN MCP connection check failed:", type(e).__name__)
    sys.exit(1)
PY
  if [[ $? -ne 0 ]]; then return 1; fi
  codex mcp remove uefnmcp >/dev/null 2>&1 || true
  codex mcp add uefnmcp --url https://uefnmcp.com/mcp --bearer-token-env-var UEFNMCP_KEY || return 1
  python3 - <<'CONFIG' || return 1
import os, pathlib, re, tomllib, tempfile
p = pathlib.Path(os.environ.get("CODEX_HOME") or pathlib.Path.home()/".codex")/"config.toml"
original = p.read_text()
pattern = r"(?m)^\[mcp_servers\.uefnmcp\][ \t]*\r?$"
if len(re.findall(pattern, original)) != 1:
    raise SystemExit("Cannot safely identify Codex server table; no header changes made.")
config = tomllib.loads(original)
server = config["mcp_servers"]["uefnmcp"]
if "http_headers" not in server:
    updated = re.sub(pattern, lambda m: m.group(0)+'\nhttp_headers = { "User-Agent" = "fortnite-world-codex/1.1" }', original)
    parsed = tomllib.loads(updated)
    assert parsed["mcp_servers"]["uefnmcp"]["bearer_token_env_var"] == "UEFNMCP_KEY"
    with tempfile.NamedTemporaryFile(mode="w", dir=p.parent, delete=False) as out:
        out.write(updated)
        temp = pathlib.Path(out.name)
    os.replace(temp,p)
else:
    print("Existing custom HTTP headers preserved.")
CONFIG
  codex mcp list
  echo "Configuration complete. Start Codex in THIS terminal to inherit the key."
  echo "For future sessions, use a repository-scoped Codespaces secret named UEFNMCP_KEY."
}
fortnite_connect
