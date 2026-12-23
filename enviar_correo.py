import os
import smtplib
from datetime import datetime
from email.message import EmailMessage
from dotenv import load_dotenv

load_dotenv()


def enviar_reporte_pdf(ruta_pdf="reporte_diario.pdf", tipo_reporte=None):
    emisor = os.getenv("EMAIL_EMISOR")
    password = os.getenv("EMAIL_APP_PASSWORD")
    destino = os.getenv("EMAIL_DESTINO")

    if not all([emisor, password, destino]):
        print("Faltan variables de correo en .env. Se omite el envío.")
        return

    if tipo_reporte is None:
        tipo_reporte = "semanal" if "semanal" in os.path.basename(ruta_pdf).lower() else "diario"

    fecha = datetime.now().strftime("%d/%m/%Y")
    fecha_iso = datetime.now().strftime("%Y-%m-%d")

    msg = EmailMessage()
    if tipo_reporte == "semanal":
        msg["Subject"] = f"Radar de Empleo TI - Resumen Semanal {fecha}"
        cuerpo = (
            "Hola,\n\nAdjunto tienes el reporte semanal con el análisis de skills "
            "más solicitados y las brechas frente a tu perfil.\n"
        )
        nombre_adjunto = f"reporte_semanal_{fecha_iso}.pdf"
    else:
        msg["Subject"] = f"Radar de Empleo TI - Reporte Diario {fecha}"
        cuerpo = (
            "Hola,\n\nAdjunto tienes el reporte diario con el Top de skills más pedidos "
            "y las ofertas compatibles ordenadas por match.\n"
        )
        nombre_adjunto = f"reporte_empleo_{fecha_iso}.pdf"

    msg["From"] = emisor
    msg["To"] = destino
    msg.set_content(cuerpo)

    with open(ruta_pdf, "rb") as f:
        msg.add_attachment(
            f.read(),
            maintype="application",
            subtype="pdf",
            filename=nombre_adjunto,
        )

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
        smtp.login(emisor, password)
        smtp.send_message(msg)

    print(f"Correo enviado correctamente a {destino} ({nombre_adjunto})")


if __name__ == "__main__":
    enviar_reporte_pdf()