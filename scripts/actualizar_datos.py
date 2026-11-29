#!/usr/bin/env python3
"""Actualiza los datos públicos del portal desde las fuentes primarias.

Fuentes:
  - Zenodo REST API: registros cuyo creador declara el ORCID del autor
    (última versión de cada obra + conteo de versiones).
  - ORCID public API v3.0: obras declaradas en el perfil.

Escribe:
  datos/zenodo.json   una entrada por obra (DOI de concepto), con métricas
  datos/orcid.json    obras del perfil ORCID con sus DOI
  datos/estado.json   fecha de corte y totales

Si una fuente falla, el script termina con error y no toca los archivos,
para que el sitio conserve el último corte válido.

Uso:  python3 scripts/actualizar_datos.py
"""
import datetime as dt
import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

ORCID = "0009-0005-6358-9910"
RAIZ = Path(__file__).resolve().parent.parent
DATOS = RAIZ / "datos"
UA = "geozunac3536-jpg.github.io/actualizar_datos (+https://geozunac3536-jpg.github.io/)"


def get_json(url, intentos=4):
    for i in range(intentos):
        try:
            req = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except Exception as e:  # noqa: BLE001
            if i == intentos - 1:
                raise RuntimeError(f"{url}: {e}") from e
            time.sleep(3 * (i + 1))


def zenodo_buscar(all_versions):
    q = urllib.parse.quote(f'creators.orcid:"{ORCID}"')
    url = f"https://zenodo.org/api/records?q={q}&size=25&page=1&sort=newest"
    if all_versions:
        url += "&all_versions=true"
    hits = []
    while url:
        r = get_json(url)
        hits.extend(r["hits"]["hits"])
        url = r.get("links", {}).get("next")
        time.sleep(0.6)
    return hits


def normalizar(h, versiones, dois_version):
    m = h["metadata"]
    s = h.get("stats", {})
    lic = m.get("license") or {}
    return {
        "id": h["id"],
        "doi": h.get("doi"),
        "conceptdoi": h.get("conceptdoi"),
        "titulo": " ".join((m.get("title") or "").split()),
        "version": m.get("version"),
        "tipo": (m.get("resource_type") or {}).get("title"),
        "publicado": m.get("publication_date"),
        "licencia": lic.get("id") if isinstance(lic, dict) else lic,
        "versiones": versiones,
        "dois_version": dois_version,
        "creado": (h.get("created") or "")[:10],
        "vistas": s.get("views", 0),
        "vistas_unicas": s.get("unique_views", 0),
        "descargas": s.get("downloads", 0),
        "descargas_unicas": s.get("unique_downloads", 0),
        "url": (h.get("links") or {}).get("self_html") or f"https://zenodo.org/records/{h['id']}",
    }


def orcid_obras():
    r = get_json(f"https://pub.orcid.org/v3.0/{ORCID}/works")
    obras = []
    for g in r.get("group", []):
        w = g["work-summary"][0]
        dois = sorted({
            e["external-id-value"].lower()
            for x in g["work-summary"]
            for e in (x.get("external-ids") or {}).get("external-id", [])
            if e.get("external-id-type") == "doi"
        })
        f = w.get("publication-date") or {}
        fecha = "-".join(p["value"] for p in (f.get("year"), f.get("month"), f.get("day")) if p)
        obras.append({
            "titulo": " ".join(((w.get("title") or {}).get("title") or {}).get("value", "").split()),
            "tipo": w.get("type"),
            "fecha": fecha,
            "dois": dois,
        })
    return obras


def main():
    ultimas = zenodo_buscar(all_versions=False)
    todas = zenodo_buscar(all_versions=True)
    if not ultimas:
        sys.exit("Zenodo no devolvió registros; se conserva el corte anterior.")
    por_concepto = {}
    for h in todas:
        por_concepto.setdefault(h.get("conceptdoi"), set()).add((h.get("doi") or "").lower())
    obras = []
    for h in ultimas:
        dv = sorted(por_concepto.get(h.get("conceptdoi")) or {(h.get("doi") or "").lower()})
        obras.append(normalizar(h, len(dv), dv))
    obras.sort(key=lambda o: (o["publicado"] or "", o["id"]), reverse=True)
    orcid = orcid_obras()

    corte = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()
    estado = {
        "corte_utc": corte,
        "orcid": ORCID,
        "zenodo_obras": len(obras),
        "zenodo_versiones": len(todas),
        "zenodo_vistas": sum(o["vistas"] for o in obras),
        "zenodo_descargas": sum(o["descargas"] for o in obras),
        "orcid_obras": len(orcid),
        "fuentes": [
            "https://zenodo.org/api/records?q=creators.orcid:%22" + ORCID + "%22",
            f"https://pub.orcid.org/v3.0/{ORCID}/works",
        ],
    }
    DATOS.mkdir(exist_ok=True)
    for nombre, contenido in (("zenodo.json", obras), ("orcid.json", orcid), ("estado.json", estado)):
        (DATOS / nombre).write_text(json.dumps(contenido, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"OK {len(obras)} obras · {len(todas)} versiones · {len(orcid)} en ORCID · corte {corte}")


if __name__ == "__main__":
    main()
