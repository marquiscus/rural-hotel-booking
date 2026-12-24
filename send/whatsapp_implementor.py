"""Implementador concreto que envía los mensajes por WhatsApp."""
import re
from urllib.parse import quote

from django.http import HttpResponseRedirect

from .send_implementor import SendImplementor


class WhatsAppImplementor(SendImplementor):
    """Implementador concreto que utiliza WhatsApp (enlaces ``wa.me``)."""

    def send(self, phone, message):
        """Abre WhatsApp con el chat del destinatario y el mensaje escrito.

        Args:
            phone (str): teléfono del destinatario con prefijo internacional
                (p. ej. ``34600123456``). Se ignora lo que no sean dígitos.
            message (str): cuerpo del mensaje.

        Returns:
            HttpResponseRedirect: redirección a
            ``https://wa.me/<telefono>?text=<mensaje>``.
        """
        digits = re.sub(r"\D", "", phone)
        return HttpResponseRedirect(
            f"https://wa.me/{digits}?text={quote(message)}")
