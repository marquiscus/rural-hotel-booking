"""Interfaz de la abstracción del patrón Bridge."""
from abc import ABC, abstractmethod


class SendAbstraction(ABC):
    """Define la interfaz de la abstracción."""

    @abstractmethod
    def send(self, phone, message):
        """Envía un mensaje al teléfono indicado.

        Args:
            phone (str): teléfono del destinatario.
            message (str): cuerpo del mensaje.

        Returns:
            HttpResponse: respuesta que se devolverá al navegador.
        """
