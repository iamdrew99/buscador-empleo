import json
import sqlite3
from datetime import datetime
from fpdf import FPDF
from evaluador import inicializar_db, normalizar_skill


def limpiar(texto):
    if not texto:
        return ""
    return str(texto).encode("latin-1", "replace").decode("latin-1")


def generar_pdf_semanal(ruta_db="ofertas.db", ruta_salida="reporte_semanal.pdf", dias=7):
    conexion = sqlite3.connect(ruta_db)
    inicializar_db(conexion)
    cursor = conexion.cursor()

    try:
        with open("mi_perfil.json", "r", encoding="utf-8") as f:
            perfil = json.load(f)
        skills_usuario = {normalizar_skill(s) for s in perfil.get("skills_actuales", [])}
    except FileNotFoundError:
        skills_usuario = set()

    cursor.execute("""
        SELECT COUNT(*)
        FROM ofertas
        WHERE COALESCE(fecha_publicacion, substr(fecha_visto, 1, 10)) >= date('now', ?)
    """, (f"-{dias} days",))
    total_ofertas_semana = cursor.fetchone()[0]

    cursor.execute("""
        SELECT
            os.skill,
            COUNT(*) as total,
            SUM(os.obligatorio) as oblig,
            GROUP_CONCAT(DISTINCT os.nivel) as niveles
        FROM oferta_skills os
        JOIN ofertas o ON o.id = os.oferta_id
        WHERE COALESCE(o.fecha_publicacion, substr(o.fecha_visto, 1, 10)) >= date('now', ?)
        GROUP BY os.skill
        ORDER BY total DESC, oblig DESC
        LIMIT 20
    """, (f"-{dias} days",))
    ranking = cursor.fetchall()
    conexion.close()

    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    ancho = pdf.epw

    fecha = datetime.now().strftime("%d/%m/%Y %H:%M")
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(ancho, 10, limpiar(f"Radar de Empleo TI - Resumen Semanal ({dias} dias)"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(100, 100, 100)
    pdf.cell(ancho, 6, limpiar(f"Generado: {fecha} | Ofertas analizadas: {total_ofertas_semana}"), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(5)

    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(ancho, 8, limpiar("Top Skills de la semana"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)

    if not ranking:
        pdf.multi_cell(ancho, 6, limpiar("No hay registros de skills en la ventana semanal."), new_x="LMARGIN", new_y="NEXT")

    brechas = []
    for skill, total, oblig, niveles in ranking:
        tiene = "SI" if normalizar_skill(skill) in skills_usuario else "NO"
        if tiene == "NO":
            brechas.append((skill, total, oblig or 0))
        linea = f"- {skill.upper()}: {total} ({oblig or 0} oblig.) | En mi perfil: {tiene} | Niveles: {niveles or 'n/a'}"
        pdf.multi_cell(ancho, 6, limpiar(linea), new_x="LMARGIN", new_y="NEXT")

    pdf.ln(6)
    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(ancho, 8, limpiar("Prioridad de estudio (brechas vs tu perfil)"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)

    if not brechas:
        pdf.multi_cell(ancho, 6, limpiar("Cubres todos los skills del top semanal."), new_x="LMARGIN", new_y="NEXT")
    else:
        for skill, total, oblig in brechas[:8]:
            pdf.multi_cell(ancho, 6, limpiar(f"- Reforzar {skill} ({total} menciones, {oblig} obligatorias)"), new_x="LMARGIN", new_y="NEXT")

    pdf.output(ruta_salida)
    print(f"\nPDF semanal generado correctamente: {ruta_salida}")


if __name__ == "__main__":
    generar_pdf_semanal()