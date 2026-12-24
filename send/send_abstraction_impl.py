"""Implementación de la abstracción del patrón Bridge."""
from .console_implementor import ConsoleImplementor
from .send_abstraction import SendAbstraction
from .telegram_implementor import TelegramImplementor
from .whatsapp_implementor import WhatsAppImplementor


class SendAbstractionImpl(SendAbstraction):
    """Implementa la abstracción delegando en un objeto implementador."""

    def __init__(self, source_request, method):
        """Inicializa el objeto delegado según el medio de envío escogido.

        Args:
            source_request (HttpRequest): petición desde la que se realiza
                el envío.
            method (str): medio de envío: ``"WHATSAPP"`` (por defecto),
                ``"TELEGRAM"`` o ``"CONSOLE"``.
        """
        method = (method or "").upper()
        if method == "TELEGRAM":
            self._implementor = TelegramImplementor()
        elif method == "CONSOLE":
            self._implementor = ConsoleImplementor(source_request)
        else:
            self._implementor = WhatsAppImplementor()

    def send(self, phone, message):
        """Envía el mensaje a través del objeto delegado.

        Args:
            phone (str): teléfono del destinatario.
            message (str): cuerpo del mensaje.

        Returns:
            HttpResponse: respuesta generada por el objeto delegado.
        """
        return self._implementor.send(phone, message)
