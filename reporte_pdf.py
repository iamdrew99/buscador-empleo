import sqlite3
from datetime import datetime
from fpdf import FPDF


def limpiar(texto):
    if not texto:
        return ""
    return str(texto).encode("latin-1", "replace").decode("latin-1")


def generar_pdf(ruta_db="ofertas.db", ruta_salida="reporte_diario.pdf"):
    conexion = sqlite3.connect(ruta_db)
    cursor = conexion.cursor()

    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    ancho = pdf.epw  # Ancho útil real de la página

    # Encabezado
    fecha = datetime.now().strftime("%d/%m/%Y %H:%M")
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(ancho, 10, limpiar("Radar de Empleo TI - Reporte Diario"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(100, 100, 100)
    pdf.cell(ancho, 6, limpiar(f"Actualizado: {fecha}"), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    # Sección 1: Top 15 Skills
    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(ancho, 8, limpiar("1. Top 15 Skills mas solicitados"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)

    cursor.execute("""
        SELECT skill, COUNT(*) as total, SUM(obligatorio) as oblig, GROUP_CONCAT(DISTINCT nivel)
        FROM oferta_skills
        GROUP BY skill
        ORDER BY total DESC
        LIMIT 15
    """)
    for skill, total, oblig, niveles in cursor.fetchall():
        linea = f"- {skill.upper()}: {total} ofertas ({oblig} oblig.) | Niveles: {niveles}"
        pdf.multi_cell(ancho, 6, limpiar(linea), new_x="LMARGIN", new_y="NEXT")

    pdf.ln(6)

    # Sección 2: Ofertas recomendadas
    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(ancho, 8, limpiar("2. Ofertas ordenadas por compatibilidad"), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)

    cursor.execute("""
        SELECT estado, match_porcentaje, puesto, empresa, modalidad, ingles, skills_faltantes, url
        FROM ofertas
        WHERE estado != 'descartada'
        ORDER BY match_porcentaje DESC
        LIMIT 20
    """)
    ofertas = cursor.fetchall()

    if not ofertas:
        pdf.set_font("Helvetica", "", 10)
        pdf.cell(ancho, 6, limpiar("No hay ofertas compatibles por ahora."), new_x="LMARGIN", new_y="NEXT")

    for estado, match, puesto, empresa, modalidad, ingles, faltantes, url in ofertas:
        pdf.set_font("Helvetica", "B", 11)
        pdf.set_text_color(20, 60, 120)
        pdf.multi_cell(ancho, 6, limpiar(f"[{estado.upper()} | {match}%] {puesto}"), new_x="LMARGIN", new_y="NEXT")

        pdf.set_font("Helvetica", "", 10)
        pdf.set_text_color(0, 0, 0)
        pdf.multi_cell(ancho, 5, limpiar(f"Empresa: {empresa} | {modalidad} | Ingles: {ingles}"), new_x="LMARGIN", new_y="NEXT")

        if faltantes:
            pdf.set_text_color(160, 40, 40)
            pdf.multi_cell(ancho, 5, limpiar(f"Te falta reforzar: {faltantes}"), new_x="LMARGIN", new_y="NEXT")

        if url:
            pdf.set_text_color(0, 102, 204)
            pdf.set_font("Helvetica", "U", 9)
            pdf.cell(ancho, 5, "Abrir oferta en el navegador", new_x="LMARGIN", new_y="NEXT", link=url)

        pdf.set_text_color(0, 0, 0)
        pdf.ln(4)

    conexion.close()
    pdf.output(ruta_salida)
    print(f"\nPDF generado correctamente: {ruta_salida}")


if __name__ == "__main__":
    generar_pdf()