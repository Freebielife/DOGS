"""Bundle a configured, independent observatory into one HTML file."""
import base64
import json
from pathlib import Path
from scripts.icon_pack import embedded_script
from scripts.project_runtime import publish_html

ROOT = Path(__file__).resolve().parent
WEB = ROOT / "web"
template = (WEB / "page.html").read_text()
for marker, filename in (
    ("/*LOADER*/", "snapshot-loader.js"),
    ("/*MARKET_CAP*/", "market-cap.js"),
    ("/*STYLE*/", "style.css"),
    ("/*APP*/", "app.js"),
):
    content = (WEB / filename).read_text()
    if filename == "style.css":
        content += "\n" + (WEB / "telegram-taste.css").read_text()
    template = template.replace(marker, content)
template = template.replace("/*ICONS*/", embedded_script())
if (WEB / "project-logo.webp").exists():
    art = "data:image/webp;base64," + base64.b64encode((WEB / "project-logo.webp").read_bytes()).decode("ascii")
else:
    raise ValueError("Official hero logo missing; restore it from metadata or project website")
background = "data:image/svg+xml;base64," + base64.b64encode(
    b'<svg xmlns="http://www.w3.org/2000/svg" width="120" height="120">'
    b'<rect width="120" height="120" fill="#090e18"/>'
    b'<path d="M0 0L120 120M120 0L0 120" stroke="#25415a" stroke-opacity=".3"/>'
    b'</svg>').decode("ascii")
if (WEB / "project-background.webp").exists():
    background = "data:image/webp;base64," + base64.b64encode(
        (WEB / "project-background.webp").read_bytes()).decode("ascii")
template = template.replace("__PROJECT_ART__", art).replace("__PROJECT_BG__", background)
snapshot = json.loads((ROOT / "data/snapshot.json").read_text())
from scripts.snapshot_codec import encode, decode, offline_seed
payload = encode(snapshot)
assert decode(payload) == snapshot
needle = 'JSON.parse($("snapshot").textContent)'
assert template.count(needle) == 1
template = template.replace(needle, 'await decodeEmbeddedSnapshot($("snapshot").textContent)')
start = template.rfind("<script>", 0, template.index("await decodeEmbeddedSnapshot"))
end = template.index("</script>", start)
assert start >= 0
decoder = "async function decodeEmbeddedSnapshot(text){\n const obj=JSON.parse(text);\n if(obj.codec!==\"gzip-v1\")return obj;\n try {\n  const bytes=Uint8Array.from(atob(obj.data),c=>c.charCodeAt(0));\n  const stream=new Blob([bytes]).stream().pipeThrough(new DecompressionStream(\"gzip\"));\n  return JSON.parse(await new Response(stream).text());\n } catch(error) {\n  const response=await fetch(\"https://raw.githubusercontent.com/Freebielife/DOGS/main/data/snapshot.json?v=\"+Date.now(),{cache:\"no-store\"});\n  if(!response.ok)throw error;\n  const next=await response.json();\n  if(next.token!==obj.token||next.schema!==1||next.updated<obj.updated)throw error;\n  return next;\n }\n}\n"
template = template[:start+8] + "(async()=>{\\n".replace("\\n","\n") + decoder + template[start+8:end] + "\n})().catch(error=>{console.error(error);const status=document.getElementById('syncStatus');if(status)status.textContent='Не удалось загрузить данные / Data unavailable';});" + template[end:]
result = template.replace("__SNAPSHOT__", payload)
if len(result.encode("utf-8")) > 2200000:
    for row_limit in (20000, 10000, 5000, 2500, 1000, 500, 100):
        seed = offline_seed(snapshot, row_limit)
        payload = encode(seed).replace("<", r"\u003c")
        assert decode(payload) == seed
        result = template.replace("__SNAPSHOT__", payload)
        if len(result.encode("utf-8")) <= 2200000:
            break

if any(x in result for x in ("/*APP*/", "/*STYLE*/", "/*LOADER*/", "/*MARKET_CAP*/",
                             "__PROJECT_ART__", "__PROJECT_BG__", "__BADGE_")):
    raise ValueError("Unresolved template marker")
publish_html(ROOT, result, snapshot)
