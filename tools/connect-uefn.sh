#!/usr/bin/env bash
# Run from an interactive Codespace terminal: source tools/connect-uefn.sh
# No keys are written to disk or Git. No browser OAuth, no paid provisioning.
fortnite_connect() {
  if ! command -v codex >/dev/null || ! command -v python3 >/dev/null; then
    echo "Codex and Python 3 must already be installed."; return 1
  fi
  if [[ -z "${UEFNMCP_KEY:-}" ]]; then
    read -r -s -p "Paste your NEW UEFN MCP key, then press Enter: " UEFNMCP_KEY
    echo
  fi
  if [[ "$UEFNMCP_KEY" != uefn_sk_* ]]; then
    echo "Key format not recognized."; unset UEFNMCP_KEY; return 1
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
           "Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
def call(method, params, request_id=None):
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
    print("UEFN MCP connection failed: HTTP", e.code)
    sys.exit(1)
except Exception as e:
    print("UEFN MCP connection check failed:", type(e).__name__)
    sys.exit(1)
PY
  if [[ $? -ne 0 ]]; then return 1; fi
  codex mcp remove uefnmcp >/dev/null 2>&1 || true
  codex mcp add uefnmcp --url https://uefnmcp.com/mcp --bearer-token-env-var UEFNMCP_KEY || return 1
  codex mcp list
  echo "Configuration complete. Start Codex in THIS terminal to inherit the key."
  echo "For future sessions, use a repository-scoped Codespaces secret named UEFNMCP_KEY."
}
fortnite_connect
