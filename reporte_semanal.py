import json
import os
import sqlite3
from datetime import datetime
from fpdf import FPDF
from evaluador import inicializar_db, normalizar_skill


def limpiar(texto):
    if not texto:
        return ""
    return str(texto).encode("latin-1", "replace").decode("latin-1")


def _expr_fecha(alias=""):
    pref = f"{alias}." if alias else ""
    return f"COALESCE(NULLIF(substr({pref}fecha_publicacion, 1, 10), ''), substr({pref}fecha_visto, 1, 10))"


def _diagnosticar_y_validar_db(ruta_db):
    if not os.path.exists(ruta_db):
        print(f"[DB] {ruta_db} no existe; se creara nueva.")
        return

    tam = os.path.getsize(ruta_db)
    with open(ruta_db, "rb") as f:
        cabecera = f.read(16)
    print(f"[DB] {ruta_db} | tam={tam} bytes | cabecera={cabecera!r}")

    try:
        con = sqlite3.connect(ruta_db)
        res = con.execute("PRAGMA quick_check").fetchone()
        con.close()
        if not res or res[0] != "ok":
            raise sqlite3.DatabaseError(f"quick_check fallo: {res}")
    except sqlite3.DatabaseError as exc:
        respaldo = f"{ruta_db}.corrupta"
        print(f"[DB] ADVERTENCIA: {ruta_db} no es valida ({exc}). Respaldando en {respaldo}...")
        if os.path.exists(respaldo):
            os.remove(respaldo)
        os.replace(ruta_db, respaldo)


def generar_pdf_semanal(ruta_db="ofertas.db", ruta_salida="reporte_semanal.pdf", dias=7):
    _diagnosticar_y_validar_db(ruta_db)

    conexion = sqlite3.connect(ruta_db)
    inicializar_db(conexion)
    cursor = conexion.cursor()

    try:
        with open("mi_perfil.json", "r", encoding="utf-8") as f:
            perfil = json.load(f)
        skills_usuario = {normalizar_skill(s) for s in perfil.get("skills_actuales", [])}
    except FileNotFoundError:
        skills_usuario = set()

    expr_o = _expr_fecha()
    expr_join = _expr_fecha("o")

    cursor.execute(
        f"SELECT COUNT(*) FROM ofertas WHERE {expr_o} >= date('now', ?)",
        (f"-{dias} days",),
    )
    total_ofertas_ventana = cursor.fetchone()[0]

    usando_historico = False
    if total_ofertas_ventana > 0:
        total_ofertas = total_ofertas_ventana
        cursor.execute(
            f"""
            SELECT
                os.skill,
                COUNT(*) AS total,
                SUM(os.obligatorio) AS oblig,
                GROUP_CONCAT(DISTINCT os.nivel) AS niveles
            FROM oferta_skills os
            JOIN ofertas o ON o.id = os.oferta_id
            WHERE {expr_join} >= date('now', ?)
            GROUP BY os.skill
            ORDER BY total DESC, oblig DESC
            LIMIT 20
            """,
            (f"-{dias} days",),
        )
        ranking = cursor.fetchall()
    else:
        usando_historico = True
        cursor.execute("SELECT COUNT(*) FROM ofertas")
        total_ofertas = cursor.fetchone()[0]
        cursor.execute(
            """
            SELECT
                os.skill,
                COUNT(*) AS total,
                SUM(os.obligatorio) AS oblig,
                GROUP_CONCAT(DISTINCT os.nivel) AS niveles
            FROM oferta_skills os
            JOIN ofertas o ON o.id = os.oferta_id
            GROUP BY os.skill
            ORDER BY total DESC, oblig DESC
            LIMIT 20
            """
        )
        ranking = cursor.fetchall()

    conexion.close()

    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    ancho = pdf.epw

    fecha = datetime.now().strftime("%d/%m/%Y %H:%M")
    etiqueta_ventana = (
        f"historico completo (sin datos en ultimos {dias} dias)"
        if usando_historico
        else f"ultimos {dias} dias"
    )

    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(ancho, 10, limpiar(f"Radar de Empleo TI - Resumen Semanal ({dias} dias)"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(100, 100, 100)
    pdf.multi_cell(
        ancho,
        6,
        limpiar(f"Generado: {fecha} | Ofertas analizadas: {total_ofertas} | Ventana: {etiqueta_ventana}"),
        new_x="LMARGIN",
        new_y="NEXT",
    )
    pdf.ln(5)

    # Top skills
    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(ancho, 8, limpiar("Top Skills"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)

    if not ranking:
        pdf.multi_cell(
            ancho,
            6,
            limpiar("No hay registros de skills en ofertas.db todavía."),
            new_x="LMARGIN",
            new_y="NEXT",
        )

    brechas = []
    for skill, total, oblig, niveles in ranking:
        tiene = "SI" if normalizar_skill(skill) in skills_usuario else "NO"
        if tiene == "NO":
            brechas.append((skill, total, oblig or 0))
        linea = (
            f"- {skill.upper()}: {total} ({oblig or 0} oblig.) "
            f"| En mi perfil: {tiene} | Niveles: {niveles or 'n/a'}"
        )
        pdf.multi_cell(ancho, 6, limpiar(linea), new_x="LMARGIN", new_y="NEXT")

    pdf.ln(6)

    # Brechas
    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(ancho, 8, limpiar("Prioridad de estudio (brechas vs tu perfil)"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)

    if not ranking:
        pdf.multi_cell(
            ancho,
            6,
            limpiar("Sin datos suficientes para calcular brechas."),
            new_x="LMARGIN",
            new_y="NEXT",
        )
    elif not brechas:
        pdf.multi_cell(
            ancho,
            6,
            limpiar("Cubres todos los skills del top analizado."),
            new_x="LMARGIN",
            new_y="NEXT",
        )
    else:
        for skill, total, oblig in brechas[:8]:
            pdf.multi_cell(
                ancho,
                6,
                limpiar(f"- Reforzar {skill} ({total} menciones, {oblig} obligatorias)"),
                new_x="LMARGIN",
                new_y="NEXT",
            )

    pdf.output(ruta_salida)
    print(f"\nPDF semanal generado correctamente: {ruta_salida} (historico={usando_historico}, ofertas={total_ofertas})")


if __name__ == "__main__":
    generar_pdf_semanal()