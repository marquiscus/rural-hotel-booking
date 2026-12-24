"""Formularios de la aplicación de gestión de reservas."""

from django import forms
from django.core.exceptions import ValidationError
from django.forms import BaseInlineFormSet, inlineformset_factory

from .models import Habitacion, Ocupacion, Reserva


class HabitacionForm(forms.ModelForm):
    """Formulario para crear y modificar habitaciones."""

    class Meta:
        model = Habitacion
        fields = ["identificador", "descripcion", "max_ocupantes",
                  "precio_noche", "recargo"]
        labels = {
            "identificador": "Identificador",
            "descripcion": "Descripción",
            "max_ocupantes": "Máx. ocupantes",
            "precio_noche": "Precio por noche (€)",
            "recargo": "Recargo (%)",
        }


class ReservaForm(forms.ModelForm):
    """Formulario con los datos propios de una reserva.

    Al validarlo con ``is_valid()`` se ejecuta también
    `reservas.models.Reserva.clean`, que comprueba las fechas y que el móvil
    no tenga otra reserva en las mismas fechas.
    """

    class Meta:
        model = Reserva
        fields = ["nombre_cliente", "movil", "fecha_entrada", "fecha_salida"]
        labels = {
            "nombre_cliente": "Nombre",
            "movil": "Móvil",
            "fecha_entrada": "Entrada",
            "fecha_salida": "Salida",
        }
        widgets = {
            "fecha_entrada": forms.DateInput(attrs={"type": "date"},
                                             format="%Y-%m-%d"),
            "fecha_salida": forms.DateInput(attrs={"type": "date"},
                                            format="%Y-%m-%d"),
        }


class OcupacionForm(forms.ModelForm):
    """Formulario de una habitación de la reserva y su número de ocupantes."""

    class Meta:
        model = Ocupacion
        fields = ["habitacion", "num_ocupantes"]
        labels = {"habitacion": "Habitación", "num_ocupantes": "Ocupantes"}

    def __init__(self, *args, **kwargs):
        """Inicializa el formulario mostrando los datos de cada habitación."""
        super().__init__(*args, **kwargs)
        self.fields["habitacion"].label_from_instance = (
            lambda h: f"{h.identificador} · {h.descripcion} "
                      f"(máx. {h.max_ocupantes}, {h.precio_noche} €/noche)")


class BaseOcupacionFormSet(BaseInlineFormSet):
    """Conjunto de formularios con las habitaciones de una reserva.

    Comprueba las condiciones de la reserva que dependen de las habitaciones
    seleccionadas, que no se pueden comprobar en el modelo `Reserva` porque
    todavía no están guardadas cuando se valida.
    """

    def clean(self):
        """Comprueba la capacidad y la disponibilidad de las habitaciones.

        Comprueba que queda al menos una habitación, que ninguna supera su
        número máximo de ocupantes y que ninguna está incluida en otra
        reserva con fechas que se solapen. Que no se repita una habitación
        lo comprueba ya Django por la restricción de unicidad de
        `reservas.models.Ocupacion`.

        Raises:
            ValidationError: si alguna de las condiciones no se cumple.
        """
        super().clean()
        if any(self.errors):
            return
        reserva = self.instance
        fechas_validas = (reserva.fecha_entrada and reserva.fecha_salida
                          and reserva.fecha_salida > reserva.fecha_entrada)
        errores = []
        vistas = set()
        for form in self.forms:
            if not form.cleaned_data or self._should_delete_form(form):
                continue
            habitacion = form.cleaned_data["habitacion"]
            ocupantes = form.cleaned_data["num_ocupantes"]
            vistas.add(habitacion)
            if ocupantes < 1:
                errores.append(f"{habitacion}: debe haber al menos un "
                               "ocupante.")
            elif ocupantes > habitacion.max_ocupantes:
                errores.append(f"{habitacion}: se supera el máximo de "
                               f"{habitacion.max_ocupantes} ocupantes.")
            if fechas_validas:
                solapes = Ocupacion.objects.filter(
                    habitacion=habitacion,
                    reserva__fecha_entrada__lt=reserva.fecha_salida,
                    reserva__fecha_salida__gt=reserva.fecha_entrada,
                ).exclude(reserva__pk=reserva.pk)
                if solapes.exists():
                    errores.append(f"La habitación {habitacion} no está "
                                   "disponible en esas fechas.")
        if not vistas:
            errores.append("Selecciona al menos una habitación.")
        if errores:
            raise ValidationError(errores)


# Formset de las habitaciones de una reserva: al menos una habitación
OcupacionFormSet = inlineformset_factory(
    Reserva, Ocupacion, form=OcupacionForm, formset=BaseOcupacionFormSet,
    extra=3, min_num=1, can_delete=True)
