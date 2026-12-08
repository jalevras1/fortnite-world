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
    # Exact relay status name confirmed by live tool discovery.
    # Do not register a fake editor, queue jobs, or infer a project ID.
    matches = [t for t in tools if t.get("name") == "editor_relay_status"]
    if len(matches) != 1:
        print("Relay status tool unavailable; no editor access established.")
    else:
        schema = matches[0].get("inputSchema", {})
        required = schema.get("required", [])
        if required:
            print("Relay status requires:", ", ".join(required))
            print("A real UEFN project/relay must be identified; no invented arguments used.")
        else:
            reply = result(call("tools/call", {"name":"editor_relay_status","arguments":{}},100))
            if reply.get("isError"):
                print("Relay status returned an error; no editor access established.")
            else:
                data = reply.get("structuredContent")
                if not isinstance(data, dict):
                    for part in reply.get("content", []):
                        if part.get("type") == "text":
                            try:
                                parsed = json.loads(part["text"])
                                if isinstance(parsed, dict):
                                    data = parsed
                                    break
                            except (ValueError, KeyError):
                                pass
                # Display only allowlisted counts and booleans; never credentials or IDs.
                safe_keys = {"editors","machines","connections","relays","items","connected","online","available","active","registered","count","editor_count","connected_count","online_count"}
                def summarize(obj):
                    output = {}
                    for k,v in obj.items():
                        if k in safe_keys:
                            if isinstance(v, list): output[k] = len(v)
                            elif isinstance(v, (bool,int)): output[k] = v
                    for k in ("data","result","status","relay"):
                        if isinstance(obj.get(k),dict): output[k] = summarize(obj[k])
                    return output
                print("Relay status (safe fields):", json.dumps(summarize(data or {})))
                print("A connected relay still needs a real editor/project and successful read-only editor operation.")
    print("No assets changed; no paid tools requested.")
except urllib.error.HTTPError as e:
    print("Hosted MCP refused request:",stage,e.code)
    sys.exit(1)
except Exception as e:
    print("Capability check failed:",type(e).__name__)
    sys.exit(1)
