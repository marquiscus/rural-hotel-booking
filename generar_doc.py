"""Genera la documentación HTML del proyecto en la carpeta docs/."""

import os
from pathlib import Path

import django
import pdoc

# pdoc importa los módulos para documentarlos; los modelos de Django
# necesitan que antes se haya cargado la configuración del proyecto
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "T243_hotel.settings")
django.setup()

pdoc.render.configure(docformat="google")
# Los implementadores de send no están en su __all__, así que se indican
# explícitamente para que también se documenten
MODULOS_SEND = ["send", "send.send_abstraction", "send.send_abstraction_impl",
                "send.send_implementor", "send.whatsapp_implementor",
                "send.telegram_implementor", "send.console_implementor"]

pdoc.pdoc("reservas", *MODULOS_SEND, "!reservas.migrations", "!reservas.tests",
          output_directory=Path("docs"))
