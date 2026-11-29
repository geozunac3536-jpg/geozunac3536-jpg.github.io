#!/usr/bin/env python3
"""Genera index.html y sitemap.xml del dominio a partir de datos/.

Entradas: datos/zenodo.json, datos/orcid.json, datos/estado.json
          (produce datos con scripts/actualizar_datos.py)
          datos/instantaneas/huella_*.json (lectura de citas y archivo; opcional)

Uso:  python3 scripts/generar_portal.py
"""
import datetime as dt
import glob
import hashlib
import html
import json
import math
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DATOS = RAIZ / "datos"
BASE = "https://geozunac3536-jpg.github.io/"
ORCID = "0009-0005-6358-9910"

MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
MESES_L = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
           "septiembre", "octubre", "noviembre", "diciembre"]

LINEAS = [
    # clave, nombre, color, palabras clave (minúsculas), descripción, sitios
    ("derecho", "Integridad digital y derecho", "#7d5f0c",
     ["gemelo", "arco", "seals", "sellos", "legitimidad", "epistemológicas"],
     "Identidad criptográficamente sellada, derechos ARCO frente a sistemas automatizados "
     "y límites de los sellos de integridad como prueba. Incluye la trazabilidad pública "
     "de solicitudes de transparencia y de procedimientos.",
     [("Trazabilidad PNT", "trazabilidad_pnt/"),
      ("Trazabilidad de procedimientos", "trazabilidad_procedimientos/")]),
    ("atlas", "3I/ATLAS", "#1c6f63", ["atlas"],
     "Predicciones, preregistro y validaciones sobre el objeto interestelar 3I/ATLAS.",
     [("Predicciones 3I/ATLAS", "predicciones_3I_ATLAS/"),
      ("Paquete 3I/ATLAS", "3I_ATLAS_TCDS_arXiv_ready/")]),
    ("sismo", "Sismología", "#9e3449",
     ["sism", "sísm", "tectónic", "tectonic", "seismic", "geophysical", "puebla", "geosigma", "nucleación"],
     "Análisis sísmico basado en coherencia de señal, validaciones retrospectivas "
     "(Puebla–Morelos 2017, megasismos 2011–2025) y datos de corridas.",
     [("Sistema predictivo", "TCDS-SISTEMA-PREDICTIVO/"),
      ("Hunter", "TCDS-Hunter-TRL9/"),
      ("Σ-Predictivo", "TCDS_Sismo_Sigma_Predictivo/")]),
    ("mente", "Mente, biología e IA", "#6a4c99",
     ["mente", "conciencia", "bio", "prosthesis", "simbiosis", "peptide", "protein", "voluntad", "humano"],
     "El marco aplicado a cognición, interfaces humano–IA, biofísica y estructuras de "
     "proteínas y péptidos.",
     [("Reloj causal humano", "Reloj-Causal-Humano-TCDS/"),
      ("Evaluador de proteínas", "OMNIKERNEL-A-Evaluator-NO-SIM-v5-Geometry-Only-van-der-Waals-Overlap-Auditor-for-Protein-Structures/")]),
    ("metodo", "Método y proyecto", "#4f5a67",
     ["canon", "honestidad", "artefacto", "colab", "licencias", "business", "gradiente",
      "smetrics", "presentacion", "manifiesto"],
     "Canon operacional, protocolo E-Veto, entornos reproducibles, licencias y documentos "
     "del proyecto.",
     [("Canon operacional", "TCDS-/"), ("OmniKernel", "TCDS-OmniKernel/"),
      ("Σ-metrics", "Las-Sigma-Metrics/"), ("Licencias", "TCDS-LICENCIAS/")]),
    ("fisica", "Física y coherencia", "#2b4796", [],
     "Formulación de la Teoría Cromodinámica Sincrónica (TCDS): sincronón σ, campo Σ, "
     "tiempo causal, cosmología y extensiones a otras escalas.",
     [("Núcleo teórico", "Proyecto_TCDS/"), ("Paradojas resueltas", "TCDS_paradojas_resueltas/"),
      ("WARP-drive", "TCDS-WARP-drive/"), ("LBCU", "LBCU/")]),
]
ORDEN_VISUAL = ["fisica", "sismo", "atlas", "mente", "derecho", "metodo"]
LIN = {l[0]: l for l in LINEAS}

TIPO_SCHEMA = {"Dataset": "Dataset", "Software": "SoftwareSourceCode",
               "Computational notebook": "SoftwareSourceCode"}


def e(s):
    return html.escape(str(s), quote=True)


def linea_de(titulo):
    t = titulo.lower()
    for clave, _n, _c, palabras, _d, _s in LINEAS:
        if any(p in t for p in palabras):
            return clave
    return "fisica"


def limpiar(t):
    t = t.strip().strip(",").strip()
    if t.startswith('"') and t.endswith('"'):
        t = t[1:-1]
    return t.replace("$\\kappa_\\Sigma$", "κΣ").replace("(\\Sigma)", "(Σ)").replace("\\Sigma", "Σ")


def fecha_txt(f):
    p = (f or "").split("-")
    if len(p) == 3:
        return f"{int(p[2])} {MESES[int(p[1]) - 1]} {p[0]}"
    return p[0] if p and p[0] else "s/f"


def fecha_larga(d):
    return f"{d.day} de {MESES_L[d.month - 1]} de {d.year}"


def num(n):
    return f"{n:,}".replace(",", " ")


def cargar():
    z = json.loads((DATOS / "zenodo.json").read_text(encoding="utf-8"))
    o = json.loads((DATOS / "orcid.json").read_text(encoding="utf-8"))
    st = json.loads((DATOS / "estado.json").read_text(encoding="utf-8"))
    huellas = sorted(glob.glob(str(DATOS / "instantaneas" / "huella_*.json")))
    h = json.loads(Path(huellas[-1]).read_text(encoding="utf-8")) if huellas else None
    for w in z:
        w["titulo"] = limpiar(w["titulo"])
        w["linea"] = linea_de(w["titulo"])
        f = w.get("publicado") or ""
        w["fecha_eje"] = f if len(f) == 10 else (w.get("creado") or "")
    return z, o, st, h, (Path(huellas[-1]) if huellas else None)


# ---------- sismograma ----------
def sismograma(obras, corte):
    W, H, mx, base = 1000, 230, 14, 112
    fechas = [dt.date.fromisoformat(w["fecha_eje"]) for w in obras if w["fecha_eje"]]
    ini = dt.date(min(fechas).year, min(fechas).month, 1)
    fin = corte
    span = (fin - ini).days or 1
    x = lambda d: mx + (W - 2 * mx) * (d - ini).days / span  # noqa: E731
    vmax = max(w["vistas"] for w in obras) or 1
    amp = lambda v: 8 + 92 * math.sqrt(v / vmax)  # noqa: E731

    p = [f'<svg class="sismo" viewBox="0 0 {W} {H}" role="img" '
         f'aria-labelledby="sismo-t sismo-d" preserveAspectRatio="none">',
         '<title id="sismo-t">Registro de publicación</title>',
         f'<desc id="sismo-d">{len(obras)} obras en Zenodo entre {fecha_larga(ini)} y '
         f'{fecha_larga(fin)}. Cada trazo es una obra; su amplitud crece con las vistas.</desc>']
    # rejilla mensual
    d = ini
    while d <= fin:
        xx = x(d)
        p.append(f'<line class="mes" x1="{xx:.1f}" y1="12" x2="{xx:.1f}" y2="{H - 26}"/>')
        etiqueta = MESES[d.month - 1] + (f" {d.year}" if d.month == 1 or d == ini else "")
        p.append(f'<text class="mes-t" x="{xx + 3:.1f}" y="{H - 10}">{etiqueta}</text>')
        d = dt.date(d.year + (d.month == 12), d.month % 12 + 1, 1)
    p.append(f'<line class="base" x1="{mx}" y1="{base}" x2="{W - mx}" y2="{base}"/>')
    # trazos (de menor a mayor amplitud para que los grandes queden encima)
    usados = {}
    for i, w in enumerate(sorted([w for w in obras if w["fecha_eje"]], key=lambda w: w["vistas"])):
        dd = dt.date.fromisoformat(w["fecha_eje"])
        k = usados.get(dd, 0)
        usados[dd] = k + 1
        xx = x(dd) + (k * 2.4)
        a = amp(w["vistas"])
        s = 1 if (i % 2 == 0) else -1
        pts = [(xx - 3.2, base), (xx - 1.6, base - s * a * 0.35), (xx, base - s * a),
               (xx + 1.6, base + s * a * 0.55), (xx + 3.2, base - s * a * 0.15), (xx + 4.4, base)]
        path = "M" + " L".join(f"{px:.1f},{py:.1f}" for px, py in pts)
        tit = f'{w["titulo"]} ({fecha_txt(w["publicado"])}; {w["vistas"]} vistas, {w["descargas"]} descargas)'
        p.append(f'<a href="https://doi.org/{e(w["conceptdoi"])}" data-l="{w["linea"]}">'
                 f'<title>{e(tit)}</title><path d="{path}" stroke="{LIN[w["linea"]][2]}"/></a>')
    p.append("</svg>")
    return "\n".join(p)


# ---------- página ----------
def pagina(z, o, st, h, huella_path):
    corte_dt = dt.datetime.fromisoformat(st["corte_utc"])
    corte = corte_dt.date()
    por_linea = {k: [w for w in z if w["linea"] == k] for k in LIN}

    # obras ORCID con DOI que no están entre las obras Zenodo del autor
    dz = set()
    for w in z:
        dz |= {(w["conceptdoi"] or "").lower(), (w["doi"] or "").lower(), *w.get("dois_version", [])}
    orcid_otros, sin_doi = [], 0
    vistos = set()
    for w in o:
        if not w["dois"]:
            sin_doi += 1
            continue
        if set(w["dois"]) & dz:
            continue
        clave = w["dois"][0]
        if clave in vistos:
            continue
        vistos.add(clave)
        orcid_otros.append(w)
    dois_orcid = {d for w in o for d in w["dois"]}
    fuera_orcid = [w for w in z if not ({(w["conceptdoi"] or "").lower(), *w.get("dois_version", [])} & dois_orcid)]

    # lectura de la instantánea
    lect = None
    if h:
        pd = h["hechos"]["por_doi"]
        wb = h["hechos"].get("wayback") or {}
        dom = wb.get("geozunac3536-jpg.github.io/*") or {}
        regs = h["hechos"].get("wayback_registros_zenodo") or {}
        f_h = dt.datetime.fromisoformat(h["generado_utc"]).date()
        lect = {
            "fecha": fecha_larga(f_h),
            "total": len(pd),
            "dc_cita": sum(1 for v in pd.values() if (v.get("datacite_citationCount") or 0) > 0),
            "externas": sum(1 for v in pd.values() if (v.get("citas_externas_entrantes") or 0) > 0),
            "wb_dom": dom.get("urls_unicas"),
            "wb_ini": dom.get("primera", "")[:8], "wb_fin": dom.get("ultima", "")[:8],
            "wb_reg": sum(1 for v in regs.values() if v), "wb_reg_total": len(regs),
            "openalex": any("OpenAlex" in x for x in h.get("observaciones", [])),
            "archivo": huella_path.name,
            "sha": hashlib.sha256(huella_path.read_bytes()).hexdigest(),
        }

    def fwb(s):
        return fecha_larga(dt.date(int(s[:4]), int(s[4:6]), int(s[6:8]))) if len(s) == 8 else s

    # ---------- bloques ----------
    leyenda = "".join(
        f'<button type="button" class="ley" data-l="{k}" aria-pressed="false">'
        f'<i style="background:{LIN[k][2]}"></i>{e(LIN[k][1])} <span>{len(por_linea[k])}</span></button>'
        for k in ORDEN_VISUAL)

    lineas_html = []
    for k in ORDEN_VISUAL:
        _c, nombre, color, _p, desc, sitios = LIN[k]
        ws = sorted(por_linea[k], key=lambda w: w["vistas"], reverse=True)
        top = "".join(
            f'<li><a href="https://doi.org/{e(w["conceptdoi"])}">{e(w["titulo"])}</a> '
            f'<span class="dato">{fecha_txt(w["publicado"])}, {num(w["vistas"])} vistas</span></li>'
            for w in ws[:3])
        sit = "".join(f'<a href="{BASE}{s}">{e(t)}</a>' for t, s in sitios)
        lineas_html.append(
            f'<section class="linea" id="l-{k}" style="--c:{color}">'
            f'<h3>{e(nombre)}</h3><p class="cuenta">{len(ws)} obras, '
            f'{num(sum(w["vistas"] for w in ws))} vistas</p>'
            f'<p>{e(desc)}</p><p class="mas-vistas">Más consultadas</p><ol>{top}</ol>'
            f'<p class="sitios">{sit}</p></section>')

    filas = []
    for w in z:
        filas.append(
            f'<tr data-l="{w["linea"]}" data-f="{e(w["fecha_eje"])}" data-v="{w["vistas"]}" '
            f'data-d="{w["descargas"]}">'
            f'<td class="t"><a href="https://doi.org/{e(w["conceptdoi"])}">{e(w["titulo"])}</a>'
            f'<span class="doi">{e(w["conceptdoi"])}'
            + (f', {w["versiones"]} versiones' if w["versiones"] > 1 else "") +
            f'</span></td>'
            f'<td><i class="pt" style="background:{LIN[w["linea"]][2]}"></i>{e(LIN[w["linea"]][1])}</td>'
            f'<td>{e(w["tipo"] or "")}</td><td class="n">{fecha_txt(w["publicado"])}</td>'
            f'<td class="n">{num(w["vistas"])}</td><td class="n">{num(w["descargas"])}</td></tr>')

    otros_html = "".join(
        f'<li><a href="https://doi.org/{e(w["dois"][0])}">{e(limpiar(w["titulo"]))}</a> '
        f'<span class="dato">{e(w["dois"][0])}</span></li>'
        for w in sorted(orcid_otros, key=lambda w: w["titulo"].lower()))

    lect_html = ""
    if lect:
        items = [
            f"<li>De los {lect['total']} DOI revisados, ninguno recibía citas desde DOI de terceros "
            f"(DataCite y OpenCitations). DataCite marca citas en {lect['dc_cita']} DOI, pero esas "
            "relaciones van de un DOI propio a otro.</li>" if lect["externas"] == 0 else
            f"<li>{lect['externas']} DOI recibían al menos una cita desde DOI de terceros.</li>",
        ]
        if lect["wb_dom"]:
            items.append(f"<li>Internet Archive tenía {lect['wb_dom']} direcciones de este dominio, "
                         f"capturadas entre el {fwb(lect['wb_ini'])} y el {fwb(lect['wb_fin'])}; "
                         f"de los {lect['wb_reg_total']} registros de Zenodo, {lect['wb_reg']} "
                         f"{'tenía' if lect['wb_reg'] == 1 else 'tenían'} copia archivada.</li>")
        if lect["openalex"]:
            items.append("<li>OpenAlex no respondió en ese corte, así que no hay cifra de citas de esa fuente.</li>")
        lect_html = (f'<h3>Corte del {lect["fecha"]}</h3><ul>{"".join(items)}</ul>'
                     f'<p class="dato">Fuente: <a href="datos/instantaneas/{e(lect["archivo"])}">{e(lect["archivo"])}</a>, '
                     f'SHA-256 <code>{lect["sha"]}</code></p>')

    fuera_html = ""
    if fuera_orcid:
        fuera_html = ("<li>Obras en Zenodo que aún no figuran en ORCID: " +
                      "; ".join(f'<a href="https://doi.org/{e(w["conceptdoi"])}">{e(w["titulo"])}</a>'
                                for w in fuera_orcid) + ".</li>")

    # ---------- JSON-LD ----------
    partes = []
    for w in z:
        partes.append({
            "@type": TIPO_SCHEMA.get(w["tipo"], "ScholarlyArticle"),
            "name": w["titulo"],
            "identifier": f"https://doi.org/{w['conceptdoi']}",
            "url": f"https://doi.org/{w['conceptdoi']}",
            **({"datePublished": w["publicado"]} if w.get("publicado") else {}),
            "author": {"@id": f"https://orcid.org/{ORCID}"},
        })
    ld = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "Person", "@id": f"https://orcid.org/{ORCID}",
             "name": "Genaro Carrasco Ozuna", "url": BASE,
             "identifier": [f"https://orcid.org/{ORCID}", "ResearcherID OSH-8541-2025"],
             "sameAs": [f"https://orcid.org/{ORCID}",
                        "https://www.webofscience.com/wos/author/rid/OSH-8541-2025",
                        f"https://www.lens.org/lens/orcid/{ORCID}",
                        "https://github.com/geozunac3536-jpg"],
             "knowsAbout": [LIN[k][1] for k in ORDEN_VISUAL]},
            {"@type": "WebSite", "@id": BASE, "url": BASE, "inLanguage": "es",
             "name": "Genaro Carrasco Ozuna — obras y trazabilidad",
             "dateModified": st["corte_utc"], "author": {"@id": f"https://orcid.org/{ORCID}"}},
            {"@type": "ItemList", "name": "Obras con DOI en Zenodo", "numberOfItems": len(z),
             "itemListElement": [{"@type": "ListItem", "position": i + 1, "item": p}
                                 for i, p in enumerate(partes)]},
        ],
    }
    ld_txt = json.dumps(ld, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")

    hoy = fecha_larga(corte)
    total_v, total_d = st["zenodo_vistas"], st["zenodo_descargas"]
    meta_desc = (f"Obras de Genaro Carrasco Ozuna con DOI: {st['zenodo_obras']} en Zenodo y "
                 f"{st['orcid_obras']} registros en ORCID, con métricas públicas al {hoy}. "
                 "TCDS, sismología, 3I/ATLAS, integridad digital y trazabilidad.")

    inst = sorted(p.name for p in (DATOS / "instantaneas").glob("*") if p.is_file())
    inst_html = "".join(f'<li><a href="datos/instantaneas/{e(n)}">{e(n)}</a></li>' for n in inst)
    valores = dict(
        instantaneas=inst_html,
        meta_desc=e(meta_desc), ld=ld_txt, hoy=hoy, corte_iso=e(st["corte_utc"]),
        obras=st["zenodo_obras"], versiones=st["zenodo_versiones"], n_orcid=st["orcid_obras"],
        vistas=num(total_v), descargas=num(total_d),
        sismo=sismograma(z, corte), leyenda=leyenda, lineas="".join(lineas_html),
        filas="\n".join(filas), otros=otros_html, n_otros=len(orcid_otros), sin_doi=sin_doi,
        lectura=lect_html, fuera=fuera_html, anio=corte.year,
    )
    salida = PLANTILLA
    for k, v in valores.items():
        salida = salida.replace(f"%%{k}%%", str(v))
    assert "%%" not in salida, "marcador sin reemplazar"
    return salida


def sitemap(corte):
    viejo = (RAIZ / "sitemap.xml").read_text(encoding="utf-8")
    viejo = viejo.replace(
        f"<url><loc>{BASE}</loc><lastmod>", f"<url><loc>{BASE}</loc><lastmod>{corte}</lastmod></url>\n<!--x", 1)
    if "<!--x" in viejo:
        a, b = viejo.split("<!--x", 1)
        b = b.split("</url>", 1)[1]
        viejo = a + b.lstrip("\n")
    extra = f"{BASE}trazabilidad_procedimientos/"
    if extra not in viejo:
        viejo = viejo.replace(
            f"<url><loc>{BASE}trazabilidad_pnt/</loc>",
            f"<url><loc>{extra}</loc><lastmod>{corte}</lastmod></url>\n  <url><loc>{BASE}trazabilidad_pnt/</loc>", 1)
    (RAIZ / "sitemap.xml").write_text(viejo, encoding="utf-8")


PLANTILLA = (Path(__file__).resolve().parent / "plantilla_portal.html").read_text(encoding="utf-8")


def main():
    z, o, st, h, hp = cargar()
    (RAIZ / "index.html").write_text(pagina(z, o, st, h, hp), encoding="utf-8")
    sitemap(dt.datetime.fromisoformat(st["corte_utc"]).date().isoformat())
    print(f"OK index.html con {len(z)} obras; corte {st['corte_utc']}")


if __name__ == "__main__":
    main()
