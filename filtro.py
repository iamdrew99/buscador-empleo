import json
import sqlite3

SUELDO_MINIMO = 1130


def cargar_ofertas(ruta):
    with open(ruta, "r", encoding="utf-8") as archivo:
        return json.load(archivo)


def evaluar(oferta):
    if oferta["modalidad"] == "Presencial":
        return "descartada", "presencial"
    if oferta["sueldo"] is None:
        return "aprobada", "sueldo no especificado"
    if oferta["sueldo"] < SUELDO_MINIMO:
        return "descartada", "sueldo bajo"
    return "aprobada", "cumple"


ofertas = cargar_ofertas("ofertas.json")

conexion = sqlite3.connect("ofertas.db")
cursor = conexion.cursor()

cursor.execute("""
    CREATE TABLE IF NOT EXISTS evaluaciones (
        id INTEGER PRIMARY KEY,
        puesto TEXT,
        modalidad TEXT,
        sueldo INTEGER,
        resultado TEXT,
        motivo TEXT
    )
""")

cursor.execute("DELETE FROM evaluaciones")

aprobadas = []

for oferta in ofertas:
    resultado, motivo = evaluar(oferta)
    print(resultado.upper(), "|", motivo, "|", oferta["puesto"], "|", oferta["modalidad"], "|", oferta["sueldo"])
    cursor.execute(
        "INSERT INTO evaluaciones (puesto, modalidad, sueldo, resultado, motivo) VALUES (?, ?, ?, ?, ?)",
        (oferta["puesto"], oferta["modalidad"], oferta["sueldo"], resultado, motivo),
    )
    if resultado == "aprobada":
        aprobadas.append(oferta)

conexion.commit()

print("Total aprobadas:", len(aprobadas))
print("--- Resumen guardado en la base ---")
cursor.execute("SELECT resultado, motivo, COUNT(*) FROM evaluaciones GROUP BY resultado, motivo")
for fila in cursor.fetchall():
    print(fila)

conexion.close()