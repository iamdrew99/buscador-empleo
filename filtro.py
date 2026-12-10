SUELDO_MINIMO = 1130

ofertas = [
    {"puesto": "Practicante de Sistemas", "modalidad": "Remoto", "sueldo": None},
    {"puesto": "Analista Junior", "modalidad": "Presencial", "sueldo": 1500},
    {"puesto": "Practicante de Datos", "modalidad": "Híbrido", "sueldo": 1200},
    {"puesto": "Practicante de Datos", "modalidad": "Remoto", "sueldo": 1300},
    {"puesto": "Trainee Backend", "modalidad": "Híbrido", "sueldo": 1800},
    {"puesto": "Analista Junior", "modalidad": "Remoto", "sueldo": None},
    {"puesto": "Asistente TI", "modalidad": "Remoto", "sueldo": 900},
]


def evaluar(oferta):
    if oferta["modalidad"] == "Presencial":
        return "descartada", "presencial"
    if oferta["sueldo"] is None:
        return "aprobada", "sueldo no especificado"
    if oferta["sueldo"] < SUELDO_MINIMO:
        return "descartada", "sueldo bajo"
    return "aprobada", "cumple"


aprobadas = []

for oferta in ofertas:
    resultado, motivo = evaluar(oferta)
    print(resultado.upper(), "|", motivo, "|", oferta["puesto"], "|", oferta["modalidad"], "|", oferta["sueldo"])
    if resultado == "aprobada":
        aprobadas.append(oferta)

print("Total aprobadas:", len(aprobadas))

import sqlite3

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

for oferta in ofertas:
    resultado, motivo = evaluar(oferta)
    cursor.execute(
        "INSERT INTO evaluaciones (puesto, modalidad, sueldo, resultado, motivo) VALUES (?, ?, ?, ?, ?)",
        (oferta["puesto"], oferta["modalidad"], oferta["sueldo"], resultado, motivo),
    )

conexion.commit()

print("--- Resumen guardado en la base ---")
cursor.execute("SELECT resultado, motivo, COUNT(*) FROM evaluaciones GROUP BY resultado, motivo")
for fila in cursor.fetchall():
    print(fila)