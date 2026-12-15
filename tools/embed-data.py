#!/usr/bin/env python3
"""Sincroniza index.html con site-data.json (la copia fija de los textos y ajustes de la web).

Qué hace (se puede correr cuantas veces se quiera, el resultado es siempre el mismo):
  1. Escribe en el HTML el texto vigente de cada elemento con data-edit-key. Así quien
     entra (y Google / WhatsApp / redes) ve el texto real desde el primer instante,
     sin el "parpadeo" del texto viejo.
  2. Embebe site-data.json dentro del HTML (bloque SITE-DATA) para que la página aplique
     medios, marcas, portafolio y ajustes de inmediato, sin esperar una descarga.

Uso (desde la carpeta del proyecto):  python tools/embed-data.py
Correr SIEMPRE después de cambiar site-data.json y antes de publicar.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HTML = ROOT / "index.html"
DATA = ROOT / "site-data.json"
START, END = "<!--SITE-DATA-START-->", "<!--SITE-DATA-END-->"
VOID = {"img", "br", "hr", "input", "meta", "link"}


def _inline_for_p(value):
    """Un <p> no puede contener <div>/<p>: el navegador lo parte y duplica el texto.
    Para el HTML estático se usan <span style="display:block">; el JS luego pone el valor real."""
    if not re.search(r"<(div|p|ul|ol|h[1-6]|blockquote)\b", value, re.I):
        return value
    value = re.sub(r"<(div|p)\b[^>]*>", '<span style="display:block">', value, flags=re.I)
    return re.sub(r"</(div|p)>", "</span>", value, flags=re.I)


def bake_texts(html, data):
    changed = 0
    open_re = re.compile(r'<(\w+)\b[^>]*\bdata-edit-key="([^"]+)"[^>]*>')
    spans = []
    for m in open_re.finditer(html):
        tag, key = m.group(1).lower(), m.group(2)
        if tag in VOID or not isinstance(data.get(key), str):
            continue
        depth, pos = 1, m.end()
        tag_re = re.compile(r"<(/?)%s\b[^>]*>" % re.escape(tag), re.I)
        end = None
        for t in tag_re.finditer(html, pos):
            depth += -1 if t.group(1) else 1
            if depth == 0:
                end = t.start()
                break
        if end is None:
            print("AVISO: no encontré el cierre de", key, file=sys.stderr)
            continue
        spans.append((m.end(), end, key, tag))
    out, last = [], 0
    for start, end, key, tag in spans:
        if start < last:  # elemento editable dentro de otro: ya cubierto
            continue
        out.append(html[last:start])
        new = data[key]
        if tag == 'p':
            new = _inline_for_p(new)
        if html[start:end] != new:
            changed += 1
        out.append(new)
        last = end
    out.append(html[last:])
    return "".join(out), changed


def embed_json(html, payload):
    blob = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    blob = blob.replace("</", "<\\/").replace("<!--", "<\\!--")
    block = (
        START + '<script type="application/json" id="siteDataInline">' + blob + "</script>" + END
    )
    if START in html:
        a, b = html.index(START), html.index(END) + len(END)
        return html[:a] + block + html[b:]
    anchor = html.index("// ---------- CONFIGURACIÓN SUPABASE")
    script_open = html.rfind("<script>", 0, anchor)
    return html[:script_open] + block + "\n" + html[script_open:]


def main():
    payload = json.loads(DATA.read_text(encoding="utf-8"))
    with open(HTML, encoding="utf-8", newline="") as f:
        html = f.read()
    html, changed = bake_texts(html, payload["data"])
    html = embed_json(html, payload)
    with open(HTML, "w", encoding="utf-8", newline="") as f:
        f.write(html)
    print("Listo: %d textos actualizados en el HTML, datos embebidos (copia del %s)" % (changed, payload["updated_at"]))


if __name__ == "__main__":
    main()
