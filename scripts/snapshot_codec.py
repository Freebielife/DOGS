import base64
import gzip
import json

def encode(snapshot):
    raw = json.dumps(snapshot, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return json.dumps({"codec":"gzip-v1","token":snapshot["token"],"updated":snapshot["updated"],"data":base64.b64encode(gzip.compress(raw, compresslevel=9, mtime=0)).decode("ascii")}, separators=(",", ":"))

def decode(payload):
    obj = json.loads(payload)
    return json.loads(gzip.decompress(base64.b64decode(obj["data"]))) if obj.get("codec") == "gzip-v1" else obj

def offline_seed(snapshot, row_limit):
    import copy
    seed = copy.deepcopy(snapshot)
    seed["_offlineSeed"] = row_limit
    for key in ("trades", "burns", "zeroBurns"):
        part = seed.get(key)
        if not part or not isinstance(part.get("rows"), list):
            continue
        rows = part["rows"]
        if len(rows) > row_limit:
            part["rows"] = sorted(rows, key=lambda row: row.get("time", 0), reverse=True)[:row_limit]
            if "since" in part:
                part["since"] = max(part["since"], min(row.get("time", part["since"]) for row in part["rows"]))
    return seed
