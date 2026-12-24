"""Implementador concreto que envía los mensajes por Telegram."""
import re
from urllib.parse import quote

from django.http import HttpResponseRedirect

from .send_implementor import SendImplementor


class TelegramImplementor(SendImplementor):
    """Implementador concreto que utiliza Telegram (enlaces ``t.me``)."""

    def send(self, phone, message):
        """Abre Telegram con el chat del destinatario y el mensaje escrito.

        El destinatario debe permitir que le encuentren por su número de
        teléfono en sus ajustes de privacidad de Telegram.

        Args:
            phone (str): teléfono del destinatario con prefijo internacional
                (p. ej. ``34600123456``). Se ignora lo que no sean dígitos.
            message (str): cuerpo del mensaje.

        Returns:
            HttpResponseRedirect: redirección a
            ``https://t.me/+<telefono>?text=<mensaje>``.
        """
        digits = re.sub(r"\D", "", phone)
        return HttpResponseRedirect(
            f"https://t.me/+{digits}?text={quote(message)}")
