import base64
import gzip
import json

def encode(snapshot):
    raw = json.dumps(snapshot, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return json.dumps({"codec":"gzip-v1","token":snapshot["token"],"updated":snapshot["updated"],"data":base64.b64encode(gzip.compress(raw, compresslevel=9, mtime=0)).decode("ascii")}, separators=(",", ":"))

def decode(payload):
    obj = json.loads(payload)
    return json.loads(gzip.decompress(base64.b64decode(obj["data"]))) if obj.get("codec") == "gzip-v1" else obj
