#!/usr/bin/env python3
"""One-time opt-in transfer of explicitly supported SDK environment variables
to encrypted Actions secrets in the user's own Fortnite repository.
Does not search credential files, print credentials, start machines or install packages.
"""
import contextlib, os, re, subprocess, sys
REPO="jalevras1/fortnite-world"
def main():
    if sys.argv[1:] != ["--authorize"]:
        return "Use --authorize to approve saving available Lightning SDK credentials as encrypted GitHub Actions secrets."
    os.environ.update(DEBUG="0",LIGHTNING_DEBUG="0")
    key=os.environ.get("LIGHTNING_API_KEY","")
    uid=os.environ.get("LIGHTNING_USER_ID","")
    if not key:
        return "No exportable LIGHTNING_API_KEY in this Studio environment. No secrets changed. A separate CLI login or explicitly issued programmatic key is required."
    # Check that the current GitHub identity can administer Actions secrets before transferring anything.
    env={k:v for k,v in os.environ.items() if not k.startswith("LIGHTNING_")}
    env.update(GH_HOST="github.com",GH_PROMPT_DISABLED="1")
    env.pop("GH_DEBUG",None)
    def gh(args, value=None):
        return subprocess.run(["gh",*args],input=value,text=True,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=30)
    if gh(["api","--hostname","github.com","repos/"+REPO+"/actions/secrets/public-key"]).returncode:
        return "GitHub integration cannot administer Actions secrets. No secrets transferred. Repository owner authorization is needed."
    listing=gh(["secret","list","--repo",REPO,"--app","actions","--json","name"])
    if listing.returncode:
        return "Cannot verify existing Actions secrets. No secrets transferred."
    import json
    names={v["name"] for v in json.loads(listing.stdout)}
    if not uid and "LIGHTNING_USER_ID" in names:
        return "Existing user-ID secret conflicts with bearer-only authentication. No secrets changed."
    # Discover the exact existing Studio, without creating or starting one.
    with open(os.devnull,"w") as sink, contextlib.redirect_stdout(sink),contextlib.redirect_stderr(sink):
        from lightning_sdk import Studio
        s=Studio(create_ok=False)
        parts=(s.owner.name,s.teamspace.name,s.name)
        if getattr(s.machine,"slug",None)!="cpu-4":
            return "Switch to your existing free CPU Studio before authorizing."
        if s.auto_sleep is not True or s.auto_sleep_time!=600:
            return "Default 10-minute auto-sleep not confirmed. No secrets changed."
    if not all(isinstance(x,str) and re.fullmatch(r"[A-Za-z0-9_.-]+",x) and x not in (".","..") for x in parts):
        return "Could not resolve an unambiguous Studio path. No secrets transferred."
    url="https://platform.lightning.ai/"+parts[0]+"/"+parts[1]+"/studios/"+parts[2]
    secrets=[("LIGHTNING_STUDIO_URL",url)]
    if uid: secrets.append(("LIGHTNING_USER_ID",uid))
    secrets.append(("LIGHTNING_API_KEY",key))
    for name,value in secrets:
        r=gh(["secret","set",name,"--repo",REPO,"--app","actions"],value)
        if r.returncode:
            return "Could not store "+name+". Earlier entries may have been saved; no remote command started."
        print(name+": stored securely")
    print("Authorization setup complete. No machine started or GPU switched.")
    print("Live external SDK authentication still requires the GitHub workflow handshake.")
    return None
if __name__=="__main__":
    try:
        error=main()
    except Exception as e:
        error="Setup stopped ("+type(e).__name__+"). Check the reported step; no credential values printed."
    if error:
        print(error)
        sys.exit(1)
