"""Interfaz de los implementadores del patrón Bridge."""
from abc import ABC, abstractmethod


class SendImplementor(ABC):
    """Define la interfaz para las clases de la implementación.

    La interfaz no se tiene que corresponder directamente con la interfaz
    de la abstracción.
    """

    @abstractmethod
    def send(self, phone, message):
        """Realiza el envío del mensaje.

        Args:
            phone (str): teléfono del destinatario.
            message (str): cuerpo del mensaje.

        Returns:
            HttpResponse: respuesta que se devolverá al navegador.
        """
