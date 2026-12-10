import json
from jobspy import scrape_jobs

BUSQUEDAS = [
    "Practicante de Sistemas",
    "Practicante de Datos",
    "Trainee Backend",
    "Analista de Datos Junior",
]

UBICACION = "Lima, Peru"
RESULTADOS_POR_BUSQUEDA = 10  # Empieza con pocos para probar rápido y evitar bloqueos
HORAS_ANTIGUEDAD = 168        # Últimos 7 días


def recolectar_ofertas():
    ofertas_unicas = {}

    for termino in BUSQUEDAS:
        print(f"Buscando: '{termino}'...")
        try:
            df = scrape_jobs(
                site_name=["linkedin", "indeed"],
                search_term=termino,
                location=UBICACION,
                results_wanted=RESULTADOS_POR_BUSQUEDA,
                hours_old=HORAS_ANTIGUEDAD,
                country_indeed="Peru",
                fetch_description=True,  # Obligatorio para traer los requisitos
            )
        except Exception as e:
            print(f"  Error buscando '{termino}': {e}")
            continue

        if df.empty:
            print("  Sin resultados.")
            continue

        for _, fila in df.iterrows():
            url = str(fila.get("job_url") or "").strip()
            descripcion = str(fila.get("description") or "").strip()

            # Si no tiene URL o descripción, no nos sirve para extraer skills
            if not url or not descripcion or descripcion.lower() == "nan":
                continue

            if url not in ofertas_unicas:
                ofertas_unicas[url] = {
                    "url": url,
                    "portal": str(fila.get("site") or ""),
                    "termino_busqueda": termino,
                    "puesto": str(fila.get("title") or ""),
                    "empresa": str(fila.get("company") or "No especificada"),
                    "ubicacion": str(fila.get("location") or ""),
                    "es_remoto": bool(fila.get("is_remote")) if fila.get("is_remote") is not None else None,
                    "descripcion": descripcion,
                }

        print(f"  Acumuladas sin duplicados: {len(ofertas_unicas)}")

    return list(ofertas_unicas.values())


def guardar_json(ofertas, ruta="ofertas_crudas.json"):
    with open(ruta, "w", encoding="utf-8") as archivo:
        json.dump(ofertas, archivo, ensure_ascii=False, indent=2)
    print(f"\nListo. Se guardaron {len(ofertas)} ofertas en '{ruta}'.")


if __name__ == "__main__":
    ofertas = recolectar_ofertas()
    guardar_json(ofertas)