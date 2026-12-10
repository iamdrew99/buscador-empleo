import json
import sqlite3

SINONIMOS = {
    "apis": "apis rest",
    "api rest": "apis rest",
    "rest api": "apis rest",
    "ms excel": "excel",
    "microsoft excel": "excel",
    "powerbi": "power bi",
    "postgres": "postgresql",
    "js": "javascript",
    "node": "node.js",
    "reactjs": "react",
    "vuejs": "vue.js",
}


def normalizar_skill(nombre):
    limpio = (nombre or "").strip().lower()
    return SINONIMOS.get(limpio, limpio)


def cargar_json(ruta):
    with open(ruta, "r", encoding="utf-8") as f:
        return json.load(f)


def inicializar_db(conexion):
    cursor = conexion.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS ofertas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            url TEXT UNIQUE,
            portal TEXT,
            puesto TEXT,
            empresa TEXT,
            nivel_puesto TEXT,
            modalidad TEXT,
            experiencia_anios_min REAL,
            ingles TEXT,
            sueldo_monto REAL,
            sueldo_moneda TEXT,
            resumen_breve TEXT,
            match_porcentaje REAL,
            estado TEXT,
            motivo TEXT,
            skills_faltantes TEXT
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS oferta_skills (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            oferta_id INTEGER,
            skill TEXT,
            nivel TEXT,
            obligatorio INTEGER,
            FOREIGN KEY (oferta_id) REFERENCES ofertas(id)
        )
    """)
    conexion.commit()


def evaluar_oferta(oferta, perfil):
    modalidad = (oferta.get("modalidad") or "No especificada").strip()
    nivel = (oferta.get("nivel_puesto") or "No especificado").strip()
    sueldo = oferta.get("sueldo_monto")
    moneda = oferta.get("sueldo_moneda")

    skills_usuario = {normalizar_skill(s) for s in perfil["skills_actuales"]}
    obligatorios = {
        normalizar_skill(s["nombre"])
        for s in oferta.get("skills", [])
        if s.get("obligatorio") and s.get("nombre")
    }

    if obligatorios:
        coincidencias = obligatorios.intersection(skills_usuario)
        faltantes = sorted(obligatorios - skills_usuario)
        match_pct = round((len(coincidencias) / len(obligatorios)) * 100, 1)
    else:
        faltantes = []
        match_pct = 100.0

    modalidades_ok = {m.lower() for m in perfil["modalidades_permitidas"]} | {"no especificada"}
    if modalidad.lower() not in modalidades_ok:
        return match_pct, "descartada", f"modalidad ({modalidad})", faltantes
    if nivel not in perfil["niveles_objetivo"] and nivel != "No especificado":
        return match_pct, "descartada", f"nivel ({nivel})", faltantes
    if sueldo is not None and moneda == "PEN" and sueldo < perfil["sueldo_minimo"]:
        return match_pct, "descartada", f"sueldo bajo ({sueldo} PEN)", faltantes

    if match_pct >= 70:
        return match_pct, "aplica_ya", "buen match", faltantes
    elif match_pct >= 40:
        return match_pct, "casi_listo", "faltan pocos skills", faltantes
    else:
        return match_pct, "reforzar_skills", "brecha alta", faltantes


def guardar_y_reportar():
    perfil = cargar_json("mi_perfil.json")
    ofertas = cargar_json("ofertas_estructuradas.json")

    conexion = sqlite3.connect("ofertas.db")
    inicializar_db(conexion)
    cursor = conexion.cursor()

    for oferta in ofertas:
        match_pct, estado, motivo, faltantes = evaluar_oferta(oferta, perfil)

        cursor.execute("""
            INSERT INTO ofertas (
                url, portal, puesto, empresa, nivel_puesto, modalidad,
                experiencia_anios_min, ingles, sueldo_monto, sueldo_moneda,
                resumen_breve, match_porcentaje, estado, motivo, skills_faltantes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(url) DO UPDATE SET
                match_porcentaje = excluded.match_porcentaje,
                estado = excluded.estado,
                motivo = excluded.motivo,
                skills_faltantes = excluded.skills_faltantes
        """, (
            oferta["url"],
            oferta.get("portal"),
            oferta.get("puesto"),
            oferta.get("empresa"),
            oferta.get("nivel_puesto"),
            oferta.get("modalidad"),
            oferta.get("experiencia_anios_min"),
            oferta.get("ingles"),
            oferta.get("sueldo_monto"),
            oferta.get("sueldo_moneda"),
            oferta.get("resumen_breve"),
            match_pct,
            estado,
            motivo,
            ", ".join(faltantes),
        ))

        cursor.execute("SELECT id FROM ofertas WHERE url = ?", (oferta["url"],))
        oferta_id = cursor.fetchone()[0]
        cursor.execute("DELETE FROM oferta_skills WHERE oferta_id = ?", (oferta_id,))

        for s in oferta.get("skills", []):
            nombre = normalizar_skill(s.get("nombre"))
            if not nombre:
                continue
            cursor.execute(
                "INSERT INTO oferta_skills (oferta_id, skill, nivel, obligatorio) VALUES (?, ?, ?, ?)",
                (oferta_id, nombre, s.get("nivel", "no especificado"), 1 if s.get("obligatorio") else 0),
            )

    conexion.commit()

    print("\n=== TOP 15 SKILLS MÁS SOLICITADOS (Y NIVEL QUE PIDEN) ===")
    cursor.execute("""
        SELECT
            skill,
            COUNT(*) as total,
            SUM(obligatorio) as veces_obligatorio,
            GROUP_CONCAT(DISTINCT nivel) as niveles
        FROM oferta_skills
        GROUP BY skill
        ORDER BY total DESC
        LIMIT 15
    """)
    for skill, total, oblig, niveles in cursor.fetchall():
        print(f"  - {skill}: {total} ofertas ({oblig} oblig.) | Niveles: {niveles}")

    print("\n=== OFERTAS ORDENADAS POR COMPATIBILIDAD ===")
    cursor.execute("""
        SELECT estado, match_porcentaje, puesto, empresa, modalidad, ingles, skills_faltantes, url
        FROM ofertas
        WHERE estado != 'descartada'
        ORDER BY match_porcentaje DESC
        LIMIT 15
    """)
    for estado, match, puesto, empresa, modalidad, ingles, faltantes, url in cursor.fetchall():
        print(f"\n  [{estado.upper()} | {match}%] {puesto} - {empresa} ({modalidad} | Inglés: {ingles})")
        if faltantes:
            print(f"     Te falta reforzar: {faltantes}")
        print(f"     Link: {url}")

    conexion.close()


if __name__ == "__main__":
    guardar_y_reportar()