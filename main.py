from recolector import recolectar_ofertas, guardar_json
from extractor import procesar_ofertas
from evaluador import guardar_y_reportar
from reporte_pdf import generar_pdf
from enviar_correo import enviar_reporte_pdf


def ejecutar_pipeline():
    print("=== 1. RECOLECTANDO OFERTAS ===")
    ofertas = recolectar_ofertas()
    guardar_json(ofertas)

    print("\n=== 2. EXTRAYENDO SKILLS CON IA ===")
    procesar_ofertas(limite=None)

    print("\n=== 3. EVALUANDO CONTRA MI PERFIL ===")
    guardar_y_reportar()

    print("\n=== 4. GENERANDO REPORTE PDF ===")
    generar_pdf()

    print("\n=== 5. ENVIANDO CORREO ===")
    enviar_reporte_pdf()


if __name__ == "__main__":
    ejecutar_pipeline()