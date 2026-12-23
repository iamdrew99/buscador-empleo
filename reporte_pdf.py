import sqlite3
from datetime import datetime
from fpdf import FPDF
from evaluador import inicializar_db


def limpiar(texto):
    if not texto:
        return ""
    return str(texto).encode("latin-1", "replace").decode("latin-1")


def generar_pdf(
    ruta_db="ofertas.db",
    ruta_salida="reporte_diario.pdf",
    empresa=None,
    puesto=None,
    desde_fecha=None,
    solo_no_reportadas=True,
    marcar_reportadas=True,
    limite=20,
):
    conexion = sqlite3.connect(ruta_db)
    inicializar_db(conexion)
    cursor = conexion.cursor()

    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    ancho = pdf.epw

    fecha = datetime.now().strftime("%d/%m/%Y %H:%M")
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(ancho, 10, limpiar("Radar de Empleo TI - Reporte Diario"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(100, 100, 100)
    pdf.cell(ancho, 6, limpiar(f"Actualizado: {fecha}"), new_x="LMARGIN", new_y="NEXT")

    filtros = []
    if empresa:
        filtros.append(f"empresa~{empresa}")
    if puesto:
        filtros.append(f"puesto~{puesto}")
    if desde_fecha:
        filtros.append(f"desde={desde_fecha}")
    if filtros:
        pdf.cell(ancho, 5, limpiar("Filtros: " + ", ".join(filtros)), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    # Seccion 1: Top 15 Skills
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
    skills = cursor.fetchall()
    if not skills:
        pdf.multi_cell(ancho, 6, limpiar("- Sin datos de skills todavia."), new_x="LMARGIN", new_y="NEXT")
    for skill, total, oblig, niveles in skills:
        linea = f"- {skill.upper()}: {total} ofertas ({oblig or 0} oblig.) | Niveles: {niveles or 'no especificado'}"
        pdf.multi_cell(ancho, 6, limpiar(linea), new_x="LMARGIN", new_y="NEXT")

    pdf.ln(6)

    # Seccion 2: Ofertas nuevas sin repetir
    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(ancho, 8, limpiar("2. Ofertas nuevas por compatibilidad"), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)

    condiciones = ["estado != 'descartada'"]
    params = []
    if solo_no_reportadas:
        condiciones.append("COALESCE(reportado_en_pdf, 0) = 0")
    if empresa:
        condiciones.append("LOWER(COALESCE(empresa, '')) LIKE ?")
        params.append(f"%{empresa.lower()}%")
    if puesto:
        condiciones.append("LOWER(COALESCE(puesto, '')) LIKE ?")
        params.append(f"%{puesto.lower()}%")
    if desde_fecha:
        condiciones.append("COALESCE(fecha_publicacion, substr(fecha_visto, 1, 10)) >= ?")
        params.append(desde_fecha)

    sql = f"""
        SELECT id, estado, match_porcentaje, puesto, empresa, modalidad, ingles, skills_faltantes, url, fecha_publicacion
        FROM ofertas
        WHERE {' AND '.join(condiciones)}
        ORDER BY match_porcentaje DESC, id DESC
        LIMIT ?
    """
    params.append(limite)
    cursor.execute(sql, params)
    ofertas = cursor.fetchall()

    ids_incluidos = []
    if not ofertas:
        pdf.set_font("Helvetica", "", 10)
        pdf.cell(ancho, 6, limpiar("No hay ofertas nuevas sin reportar hoy."), new_x="LMARGIN", new_y="NEXT")

    for oferta_id, estado, match, puesto_txt, empresa_txt, modalidad, ingles, faltantes, url, fecha_pub in ofertas:
        ids_incluidos.append(oferta_id)
        fecha_txt = fecha_pub or "sin fecha"

        pdf.set_font("Helvetica", "B", 11)
        pdf.set_text_color(20, 60, 120)
        pdf.multi_cell(ancho, 6, limpiar(f"[{estado.upper()} | {match}%] {puesto_txt}"), new_x="LMARGIN", new_y="NEXT")

        pdf.set_font("Helvetica", "", 10)
        pdf.set_text_color(0, 0, 0)
        pdf.multi_cell(
            ancho,
            5,
            limpiar(f"Empresa: {empresa_txt} | {modalidad} | Ingles: {ingles} | Pub: {fecha_txt}"),
            new_x="LMARGIN",
            new_y="NEXT",
        )

        if faltantes:
            pdf.set_text_color(160, 40, 40)
            pdf.multi_cell(ancho, 5, limpiar(f"Te falta reforzar: {faltantes}"), new_x="LMARGIN", new_y="NEXT")

        if url:
            pdf.set_text_color(0, 102, 204)
            pdf.set_font("Helvetica", "U", 9)
            pdf.cell(ancho, 5, "Abrir oferta en el navegador", new_x="LMARGIN", new_y="NEXT", link=url)

        pdf.set_text_color(0, 0, 0)
        pdf.ln(4)

    pdf.output(ruta_salida)

    if marcar_reportadas and ids_incluidos:
        placeholders = ",".join("?" for _ in ids_incluidos)
        cursor.execute(
            f"UPDATE ofertas SET reportado_en_pdf = 1 WHERE id IN ({placeholders})",
            ids_incluidos,
        )
        conexion.commit()

    conexion.close()
    print(f"\nPDF generado correctamente: {ruta_salida} ({len(ids_incluidos)} ofertas nuevas)")


if __name__ == "__main__":
    generar_pdf()