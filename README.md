# geozunac3536-jpg.github.io

Página raíz del dominio de **Genaro Carrasco Ozuna** ([ORCID 0009-0005-6358-9910](https://orcid.org/0009-0005-6358-9910), ResearcherID OSH-8541-2025).

Reúne todas las obras con DOI depositadas en Zenodo, con sus métricas públicas, agrupadas en seis líneas de trabajo: física y coherencia (TCDS), sismología, 3I/ATLAS, mente, biología e IA, integridad digital y derecho, y método y proyecto. Cada obra enlaza a su DOI de concepto, que siempre resuelve a la versión más reciente.

Sitio: <https://geozunac3536-jpg.github.io/>

## Cómo se construye

| Archivo | Qué hace |
| :--- | :--- |
| `scripts/actualizar_datos.py` | Consulta la API de Zenodo (registros cuyo creador declara el ORCID) y la API pública de ORCID. Escribe `datos/zenodo.json`, `datos/orcid.json` y `datos/estado.json`. Si una fuente falla, no toca nada. |
| `scripts/generar_portal.py` | Genera `index.html` (con datos estructurados schema.org) y actualiza la fecha de la raíz en `sitemap.xml`. |
| `scripts/plantilla_portal.html` | Diseño de la página. |
| `datos/instantaneas/` | Cortes completos anteriores (citas DataCite/OpenCitations, Internet Archive). La página cita el más reciente con su SHA-256. |

Para actualizar:

```bash
python3 scripts/actualizar_datos.py
python3 scripts/generar_portal.py
```

Para agregar un corte completo, copie el archivo `huella_AAAAMMDD.json` a `datos/instantaneas/` y regenere.

## Rastreadores

`robots.txt` abre el dominio a buscadores, índices académicos y archivos web, y excluye las carpetas de expedientes de `trazabilidad_procedimientos/` (solo su índice público queda abierto).

## Licencias

Cada obra conserva la licencia declarada en su registro de Zenodo. Ver también [TERMS_OF_ACCESS.md](TERMS_OF_ACCESS.md) y la [licencia dual TCDS](https://github.com/geozunac3536-jpg/TCDS-OmniKernel/blob/main/LICENSE).
