"""Registro de los modelos en el sitio de administración de Django."""

from django.contrib import admin

from .models import Habitacion, Ocupacion, Reserva

admin.site.register(Habitacion)
admin.site.register(Reserva)
admin.site.register(Ocupacion)
