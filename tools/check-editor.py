#!/usr/bin/env python3
"""Read-only hosted MCP capability check. No editor writes, no paid tool calls."""
import os
if not os.environ.get("UEFNMCP_KEY"):
    raise SystemExit("Missing Codespaces secret UEFNMCP_KEY.")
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
    init = result(call("initialize", {"protocolVersion":"2025-03-26","capabilities":{},"clientInfo":{"name":"fortnite-world-connection-check","version":"1.1"}},1))
    headers["MCP-Protocol-Version"] = init["protocolVersion"]
    call("notifications/initialized", {})
    tools = []
    cursor = None
    for i in range(20):
        page = result(call("tools/list", {"cursor":cursor} if cursor else {}, i+2))
        tools.extend(page.get("tools", []))
        cursor = page.get("nextCursor")
        if not cursor: break
    print("Authenticated hosted tools:", len(tools))
    allowed = {"connected_editors","list_connected_editors","editor_list_connected","editor_connected_list","editor_relay_list","editor_relay_list_editors","editor_relay_editors"}
    matches = [t for t in tools if t.get("name") in allowed or t.get("title","").strip().lower()=="connected editors" or t.get("description","").strip().startswith("See which project machines are available")]
    matches = [t for t in matches if not t.get("inputSchema",{}).get("required")]
    if len(matches)!=1:
        print("Editor status tool not uniquely identified without project arguments. No editor call made.")
        print("Candidate status tools:", ", ".join(t["name"] for t in tools if "editor" in t.get("name","").lower() and any(w in t.get("name","").lower() for w in ("connect","status","list","relay")))[:700])
    else:
        print("Read-only editor status tool:",matches[0]["name"])
        reply = result(call("tools/call",{"name":matches[0]["name"],"arguments":{}},100))
        if reply.get("isError"):
            print("Editor status query refused or needs a project. No editor access established.")
        else:
            # Print only safe counts, not raw identifiers, tokens, or machine details.
            data=reply.get("structuredContent")
            if not isinstance(data,dict):
                for part in reply.get("content",[]):
                    if part.get("type")=="text":
                        try:
                            parsed=json.loads(part["text"])
                            if isinstance(parsed,dict): data=parsed; break
                        except (ValueError,KeyError): pass
            counts={k:len(v) for k,v in (data or {}).items() if k in ("editors","machines","connections","items") and isinstance(v,list)}
            print("Registered editor counts:",counts if counts else "not available in structured response")
            print("Registration alone is not proof of live editor control.")
    print("No assets changed; no paid tools requested.")
except urllib.error.HTTPError as e:
    print("Hosted MCP refused request:",stage,e.code)
    sys.exit(1)
except Exception as e:
    print("Capability check failed:",type(e).__name__)
    sys.exit(1)
