"""Implementador concreto que muestra los mensajes por la consola."""
from django.contrib import messages
from django.http import HttpResponseRedirect
from django.utils.http import url_has_allowed_host_and_scheme

from .send_implementor import SendImplementor


class ConsoleImplementor(SendImplementor):
    """Implementador concreto que escribe el mensaje en la consola.

    Útil para depurar sin depender de servicios externos.
    """

    def __init__(self, request):
        """Inicializa el implementador.

        Args:
            request (HttpRequest): petición desde la que se realiza el envío.
                Se usa para mostrar un aviso al usuario y volver a la página
                de origen.
        """
        self._request = request

    def send(self, phone, message):
        """Escribe el mensaje en la salida estándar del servidor.

        Args:
            phone (str): teléfono del destinatario.
            message (str): cuerpo del mensaje.

        Returns:
            HttpResponseRedirect: redirección a la página de origen, que
            mostrará un aviso de que el mensaje se ha escrito en la consola.
        """
        print(f"[ConsoleImplementor] Mensaje para {phone}: {message}",
              flush=True)
        messages.success(self._request,
                         f"Mensaje para {phone} mostrado en la consola.")
        # Solo se vuelve a la página de origen si es de esta misma web
        origen = self._request.META.get("HTTP_REFERER", "")
        if not url_has_allowed_host_and_scheme(
                origen, allowed_hosts={self._request.get_host()},
                require_https=self._request.is_secure()):
            origen = "/"
        return HttpResponseRedirect(origen)
