import json
import os
import time
from dotenv import load_dotenv
from google import genai
import sqlite3

load_dotenv()

PROMPT_SISTEMA = """Eres un analista de ofertas laborales TI en Perú y LATAM.
Tu tarea es EXTRAER datos del texto de una oferta y responder ÚNICAMENTE con un objeto JSON válido.
No evalúes ni opines. No inventes nada que no esté escrito en el texto.

REGLAS DE EXTRACCIÓN
- skills: lista de herramientas, lenguajes, frameworks, bases de datos, metodologías o conocimientos técnicos que la oferta menciona. Cada skill es un objeto con:
  - "nombre": nombre normalizado y corto (ej. "PostgreSQL" aunque diga "Postgres"; "Node.js" aunque diga "Node"; "APIs REST" aunque diga "consumo de APIs").
  - "nivel": "básico", "intermedio" o "avanzado" SOLO si el texto lo dice (o lo deja claro con años de uso). Si no lo dice, "no especificado".
  - "obligatorio": true si es requisito indispensable o está en la lista de requisitos; false si es "deseable", "valorado" o "plus".
- No incluyas competencias blandas (proactividad, trabajo en equipo) en skills; van en "competencias".
- nivel_puesto: "Practicante", "Trainee", "Junior", "Semi Senior", "Senior" o "No especificado".
- experiencia_anios_min: número de años mínimos exigidos, 0 si dice sin experiencia, null si no se menciona.
- ingles: "No mencionado", "Básico", "Intermedio" o "Avanzado". ingles_obligatorio: true, false o null.
- sueldo_monto: número mensual o null. sueldo_moneda: "PEN", "USD" o null. No conviertas monedas.
- modalidad: "Remoto", "Híbrido", "Presencial" o "No especificada".
- Si un dato no aparece, usa null o "No especificado".

FORMATO DE SALIDA (JSON estricto, con exactamente estas claves)
{
  "puesto": "",
  "empresa": "",
  "nivel_puesto": "",
  "modalidad": "",
  "ubicacion": "",
  "experiencia_anios_min": null,
  "ingles": "",
  "ingles_obligatorio": null,
  "sueldo_monto": null,
  "sueldo_moneda": null,
  "skills": [{"nombre": "", "nivel": "", "obligatorio": true}],
  "competencias": [""],
  "resumen_breve": "Máximo 2 líneas sobre qué hace el puesto."
}"""

cliente = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
MODELO = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")


def analizar_oferta(oferta):
    contenido = (
        f"Puesto: {oferta['puesto']}\n"
        f"Empresa: {oferta['empresa']}\n"
        f"Ubicación: {oferta['ubicacion']}\n"
        f"Descripción:\n{oferta['descripcion']}"
    )
    respuesta = cliente.models.generate_content(
        model=MODELO,
        contents="Evalúa la siguiente oferta laboral:\n\n" + contenido,
        config={
            "system_instruction": PROMPT_SISTEMA,
            "response_mime_type": "application/json",
            "temperature": 0,
        },
    )
    return json.loads(respuesta.text)


def obtener_urls_guardadas(ruta_db="ofertas.db"):
    if not os.path.exists(ruta_db):
        return set()
    con = sqlite3.connect(ruta_db)
    cur = con.cursor()
    cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='ofertas'")
    if not cur.fetchone():
        con.close()
        return set()
    cur.execute("SELECT url FROM ofertas")
    urls = {fila[0] for fila in cur.fetchall()}
    con.close()
    return urls


def procesar_ofertas(ruta_entrada="ofertas_crudas.json", ruta_salida="ofertas_estructuradas.json", limite=None):
    with open(ruta_entrada, "r", encoding="utf-8") as f:
        ofertas = json.load(f)

    urls_existentes = obtener_urls_guardadas()
    ofertas_nuevas = [o for o in ofertas if o["url"] not in urls_existentes]

    if limite:
        ofertas_nuevas = ofertas_nuevas[:limite]

    print(f"Total crudas: {len(ofertas)} | Ya en BD: {len(urls_existentes)} | Nuevas por analizar: {len(ofertas_nuevas)}")

    resultados = []
    for i, oferta in enumerate(ofertas_nuevas, start=1):
        print(f"[{i}/{len(ofertas_nuevas)}] Analizando: {oferta['puesto']} ({oferta['empresa']})...")
        try:
            datos_ia = analizar_oferta(oferta)
            datos_ia["url"] = oferta["url"]
            datos_ia["portal"] = oferta["portal"]
            resultados.append(datos_ia)
        except Exception as e:
            print(f"  Error: {e}")
        time.sleep(4)

    with open(ruta_salida, "w", encoding="utf-8") as f:
        json.dump(resultados, f, ensure_ascii=False, indent=2)

    print(f"\nListo. Se estructuraron {len(resultados)} ofertas nuevas en '{ruta_salida}'.")


if __name__ == "__main__":
    procesar_ofertas(limite=None)