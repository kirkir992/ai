import urllib.request
import json
import ssl
import base64
import os

TARGET_URL = "https://127.0.0.1:9200"
USER = "admin"
PASS = "NOWE_HASLO"
BATCH_SIZE = 1000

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
    "Content-Type": "application/x-ndjson"
}

opener = urllib.request.build_opener(
    urllib.request.ProxyHandler({}),
    urllib.request.HTTPSHandler(context=ctx)
)

def send_bulk(lines):
    payload = ("\n".join(lines) + "\n").encode("utf-8")
    req = urllib.request.Request(f"{TARGET_URL}/_bulk", data=payload, headers=headers, method="POST")
    with opener.open(req) as resp:
        res = json.loads(resp.read().decode("utf-8"))
        if res.get("errors"):
            print("  [!] Wystąpiły błędy w paczce podczas importu!")

for idx in INDICES:
    filename = f"{idx}.jsonl"
    if not os.path.exists(filename):
        print(f"Pomijam (brak pliku): {filename}")
        continue

    print(f"Importowanie: {idx}...")
    bulk_lines = []
    count = 0

    with open(filename, "r", encoding="utf-8") as f:
        for line in f:
            rec = json.loads(line)
            action = {"index": {"_index": idx, "_id": rec["_id"]}}
            bulk_lines.append(json.dumps(action, ensure_ascii=False))
            bulk_lines.append(json.dumps(rec["_source"], ensure_ascii=False))
            count += 1

            if count % BATCH_SIZE == 0:
                send_bulk(bulk_lines)
                bulk_lines = []

        if bulk_lines:
            send_bulk(bulk_lines)

    print(f" -> Zaimportowano {count} dokumentów do indeksu {idx}")
