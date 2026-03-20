import os
import smtplib
import logging
from abc import ABC, abstractmethod
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO)


# =============================================================================
# 1. INTERFAZ (DIP) — Define el CONTRATO, no la implementación
# =============================================================================

class MessageService(ABC):
    """Abstracción que permite intercambiar proveedores sin tocar el resto del sistema."""

    @abstractmethod
    def send(self, recipient: str, subject: str, body: str, format_type: str = "text") -> bool:
        pass


# =============================================================================
# 2. CONFIGURACIÓN SMTP (SRP) — Solo guarda datos de conexión
# =============================================================================

class SmtpConfig:
    """Responsabilidad única: almacenar la configuración del servidor SMTP."""

    def __init__(self, host: str, port: int, user: str, password: str):
        self.host = host
        self.port = port
        self.user = user
        self.password = password


# =============================================================================
# 3. VALIDADOR DE EMAIL (SRP) — Solo valida datos de entrada
# =============================================================================

class EmailValidator:
    """Responsabilidad única: validar que la dirección de correo tenga formato básico."""

    def validate(self, email: str) -> bool:
        return "@" in email and "." in email.split("@")[-1]


# =============================================================================
# 4. FORMATEADOR DE MENSAJES (SRP) — Solo construye el objeto de email
# =============================================================================

class EmailFormatter:
    """Responsabilidad única: convertir texto plano/HTML en un MIMEMultipart."""

    SUPPORTED_FORMATS = ("text", "html")

    def build(self, sender: str, recipient: str, subject: str, body: str, format_type: str) -> MIMEMultipart:
        if format_type not in self.SUPPORTED_FORMATS:
            raise ValueError(f"Formato no soportado: '{format_type}'. Usa: {self.SUPPORTED_FORMATS}")

        msg = MIMEMultipart()
        msg["From"] = sender
        msg["To"] = recipient
        msg["Subject"] = subject

        if format_type == "html":
            body = f"<html><body><p>{body}</p></body></html>"
        msg.attach(MIMEText(body, format_type))
        return msg


# =============================================================================
# 4. IMPLEMENTACIÓN GMAIL (SRP + DIP) — Solo se encarga del envío vía SMTP
# =============================================================================

class GmailEmailService(MessageService):
    """
    Implementación concreta para Gmail/SMTP.
    Depende de SmtpConfig (datos), EmailFormatter (formato) y EmailValidator (validación).
    """

    def __init__(self, config: SmtpConfig, formatter: EmailFormatter, validator: EmailValidator):
        self._config = config
        self._formatter = formatter
        self._validator = validator

    def send(self, recipient: str, subject: str, body: str, format_type: str = "text") -> bool:
        if not self._validator.validate(recipient):
            logging.error(f"Dirección inválida: {recipient}")
            return False

        try:
            msg = self._formatter.build(self._config.user, recipient, subject, body, format_type)
        except ValueError as e:
            logging.error(e)
            return False

        try:
            with smtplib.SMTP(self._config.host, self._config.port) as server:
                server.starttls()
                server.login(self._config.user, self._config.password)
                server.sendmail(self._config.user, recipient, msg.as_string())
            logging.info(f"Correo enviado exitosamente a {recipient}")
            return True
        except Exception as e:
            logging.error(f"Error al enviar correo: {e}")
            return False


# =============================================================================
# 5. MANAGER (DIP) — Depende de la abstracción, no de la implementación concreta
# =============================================================================

class NotificationManager:
    """
    Orquesta las notificaciones.
    No sabe (ni le importa) si el servicio es Email, SMS, Slack, etc.
    """

    def __init__(self, service: MessageService):
        self._service = service

    def notify(self, recipient: str, subject: str, body: str, format_type: str = "text") -> bool:
        return self._service.send(recipient, subject, body, format_type)


# =============================================================================
# EJEMPLO DE USO
# =============================================================================

if __name__ == "__main__":
    config = SmtpConfig(
        host=os.getenv("SMTP_HOST", "smtp.gmail.com"),
        port=int(os.getenv("SMTP_PORT", "587")),
        user=os.getenv("SMTP_USER", ""),
        password=os.getenv("SMTP_PASSWORD", ""),
    )

    formatter = EmailFormatter()
    validator = EmailValidator()
    gmail_service = GmailEmailService(config, formatter, validator)
    manager = NotificationManager(gmail_service)

    manager.notify(
        recipient="pedro.ruahernandez@cesunbc.edu.mx",
        subject="Ejercicio de Programación SOLID",
        body="Si recibes esto, la refactorización SOLID funciona correctamente.",
        format_type="html",
    )
