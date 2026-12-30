import os, sys, json, base64, urllib.request
from pathlib import Path
key=os.environ["BUFFER_API_KEY"]
def request(url, data, headers):
    req=urllib.request.Request(url,data=data,headers={"Authorization":"Bearer "+key,**headers})
    with urllib.request.urlopen(req,timeout=120) as r:
        return json.load(r)
def gql(q):
    r=request("https://api.buffer.com",json.dumps({"query":q}).encode(),{"Content-Type":"application/json"})
    if r.get("errors"): raise RuntimeError(str(r["errors"]))
    return r["data"]
channels=[]
for org in gql("query { account { organizations { id } } }")["account"]["organizations"]:
    for ch in gql("query { channels(input: { organizationId: "+json.dumps(org["id"])+" }) { id service } }")["channels"]:
        if ch["service"].lower()=="tiktok": channels.append((org["id"],ch["id"]))
if len(channels)!=1: raise SystemExit("Expected exactly one TikTok channel")
org,ch=channels[0]
path=Path(sys.argv[1])
data=path.read_bytes()
if not 0<len(data)<=100*1024*1024: raise SystemExit("Invalid upload size")
enc=lambda s:base64.b64encode(s.encode()).decode()
asset=request("https://uploads.buffer.com/uploads",data,{"Tus-Resumable":"1.0.0","Content-Type":"application/offset+octet-stream","Upload-Length":str(len(data)),"Upload-Metadata":"filename "+enc(path.name)+",organizationId "+enc(org)})
if asset.get("status")!="ready": raise SystemExit("Asset not ready")
q="mutation { createPost(input: { text: "+json.dumps(sys.argv[2])+", channelId: "+json.dumps(ch)+", schedulingType: automatic, mode: addToQueue, assets: [{video:{id:"+json.dumps(asset["id"])+"}}] }) { ... on PostActionSuccess { post { id } } ... on MutationError { message } } }"
result=gql(q)["createPost"]
if not result.get("post"): raise SystemExit(str(result))
print("Buffer queued post:",result["post"]["id"])
