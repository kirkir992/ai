import urllib.request
import json
import ssl
import base64

BASE_URL = "https://127.0.0.1:9200"
USER = "admin"
PASS = "fMyD!2w7TDgp1xbC"
INDICES = [
    "documents",
    "hmc_hosts",
    "aix_hosts",
    "satellite_hosts",
    "global_cve_catalog"
]

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

auth_str = base64.b64encode(f"{USER}:{PASS}".encode()).decode()
headers = {
    "Authorization": f"Basic {auth_str}",
    "Content-Type": "application/json"
}

opener = urllib.request.build_opener(
    urllib.request.ProxyHandler({}),
    urllib.request.HTTPSHandler(context=ctx)
)

def os_request(path, payload=None):
    data = json.dumps(payload).encode("utf-8") if payload else None
    req = urllib.request.Request(f"{BASE_URL}{path}", data=data, headers=headers, method="POST")
    with opener.open(req) as resp:
        return json.loads(resp.read().decode("utf-8"))

for idx in INDICES:
    print(f"Eksportowanie: {idx}...")
    res = os_request(f"/{idx}/_search?scroll=2m", {"size": 2000, "query": {"match_all": {}}})
    scroll_id = res.get("_scroll_id")
    hits = res["hits"]["hits"]
    count = 0

    with open(f"{idx}.jsonl", "w", encoding="utf-8") as f:
        while hits:
            for hit in hits:
                record = {"_id": hit["_id"], "_source": hit["_source"]}
                f.write(json.dumps(record, ensure_ascii=False) + "\n")
                count += 1
            res = os_request("/_search/scroll", {"scroll": "2m", "scroll_id": scroll_id})
            scroll_id = res.get("_scroll_id")
            hits = res["hits"]["hits"]

    if scroll_id:
        try:
            os_request("/_search/scroll", {"scroll_id": [scroll_id]})
        except Exception:
            pass
    print(f" -> Zapisano {count} rekordów do {idx}.jsonl")
