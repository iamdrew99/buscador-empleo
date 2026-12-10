import os
import smtplib
from datetime import datetime
from email.message import EmailMessage
from dotenv import load_dotenv

load_dotenv()


def enviar_reporte_pdf(ruta_pdf="reporte_diario.pdf"):
    emisor = os.getenv("EMAIL_EMISOR")
    password = os.getenv("EMAIL_APP_PASSWORD")
    destino = os.getenv("EMAIL_DESTINO")

    if not all([emisor, password, destino]):
        print("Faltan variables de correo en .env. Se omite el envío.")
        return

    fecha = datetime.now().strftime("%d/%m/%Y")
    msg = EmailMessage()
    msg["Subject"] = f"Radar de Empleo TI - Reporte {fecha}"
    msg["From"] = emisor
    msg["To"] = destino
    msg.set_content(
        "Hola,\n\nAdjunto tienes el reporte diario con el Top de skills más pedidos "
        "y las ofertas compatibles ordenadas por match.\n"
    )

    with open(ruta_pdf, "rb") as f:
        msg.add_attachment(
            f.read(),
            maintype="application",
            subtype="pdf",
            filename=f"reporte_empleo_{datetime.now().strftime('%Y-%m-%d')}.pdf",
        )

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
        smtp.login(emisor, password)
        smtp.send_message(msg)

    print(f"Correo enviado correctamente a {destino}")


if __name__ == "__main__":
    enviar_reporte_pdf()