import sys
from recolector import recolectar_ofertas, guardar_json
from extractor import procesar_ofertas
from evaluador import guardar_y_reportar
from reporte_pdf import generar_pdf
from reporte_semanal import generar_pdf_semanal
from enviar_correo import enviar_reporte_pdf


def ejecutar_pipeline(modo="diario"):
    if modo == "semanal":
        print("=== REPORTE SEMANAL DE SKILLS ===")
        generar_pdf_semanal("reporte_semanal.pdf")
        enviar_reporte_pdf("reporte_semanal.pdf", tipo_reporte="semanal")
        return

    print("=== 1. RECOLECTANDO OFERTAS ===")
    ofertas = recolectar_ofertas()
    guardar_json(ofertas)

    print("\n=== 2. EXTRAYENDO SKILLS CON IA ===")
    procesar_ofertas(limite=None)

    print("\n=== 3. EVALUANDO CONTRA MI PERFIL ===")
    guardar_y_reportar()

    print("\n=== 4. GENERANDO REPORTE PDF DIARIO ===")
    generar_pdf("reporte_diario.pdf")

    print("\n=== 5. ENVIANDO CORREO ===")
    enviar_reporte_pdf("reporte_diario.pdf", tipo_reporte="diario")


if __name__ == "__main__":
    modo_arg = sys.argv[1] if len(sys.argv) > 1 else "diario"
    ejecutar_pipeline(modo_arg)