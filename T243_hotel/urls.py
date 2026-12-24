"""Rutas de la aplicación web de gestión de reservas del hotel rural."""

from django.contrib import admin
from django.urls import path

from reservas import views as reservas

urlpatterns = [
    path("", reservas.home_view, name="home"),
    path("login/", reservas.login_view, name="login"),
    path("logout/", reservas.logout_view, name="logout"),
    path("habitaciones/", reservas.habitaciones_view, name="habitaciones"),
    path("habitaciones/crear/", reservas.crear_habitacion_view,
         name="crear_habitacion"),
    path("habitaciones/<int:habitacion_id>/editar/",
         reservas.editar_habitacion_view, name="editar_habitacion"),
    path("habitaciones/<int:habitacion_id>/eliminar/",
         reservas.eliminar_habitacion_view, name="eliminar_habitacion"),
    path("reservas/", reservas.reservas_view, name="reservas"),
    path("reservas/crear/", reservas.crear_reserva_view,
         name="crear_reserva"),
    path("reservas/acceso/", reservas.acceso_codigo_view, name="acceso"),
    path("reservas/<int:reserva_id>/", reservas.detalle_reserva_view,
         name="detalle_reserva"),
    path("reservas/<int:reserva_id>/editar/", reservas.editar_reserva_view,
         name="editar_reserva"),
    path("reservas/<int:reserva_id>/eliminar/",
         reservas.eliminar_reserva_view, name="eliminar_reserva"),
    path("reservas/<int:reserva_id>/enviar/", reservas.enviar_reserva_view,
         name="enviar_reserva"),
    path("admin/", admin.site.urls),
]
