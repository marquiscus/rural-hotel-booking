"""Modelo de datos de la aplicación de gestión de reservas del hotel rural."""

from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Habitacion(models.Model):
    """Habitación del hotel rural.

    Attributes:
        identificador (str): identificador único elegido por el propietario.
        descripcion (str): descripción de la habitación.
        max_ocupantes (int): número máximo de ocupantes.
        precio_noche (Decimal): precio por noche para un único ocupante.
        recargo (Decimal): porcentaje de recargo cuando hay más de un
            ocupante.
    """

    identificador = models.CharField(max_length=20, unique=True)
    """Identificador único elegido por el propietario."""
    descripcion = models.CharField(max_length=200)
    """Descripción de la habitación."""
    max_ocupantes = models.PositiveIntegerField(
        validators=[MinValueValidator(1)])
    """Número máximo de ocupantes (al menos 1)."""
    precio_noche = models.DecimalField(
        max_digits=8, decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))])
    """Precio por noche para un único ocupante (mayor que 0)."""
    recargo = models.DecimalField(
        max_digits=5, decimal_places=2,
        validators=[MinValueValidator(0), MaxValueValidator(100)])
    """Porcentaje de recargo cuando hay más de un ocupante (de 0 a 100)."""

    class Meta:
        ordering = ["identificador"]

    def __str__(self):
        """Devuelve el identificador de la habitación."""
        return self.identificador


class Reserva(models.Model):
    """Reserva de una o varias habitaciones del hotel.

    Attributes:
        codigo (str): código identificativo que se entrega al cliente.
            Puede estar vacío si la reserva la ha creado el propietario.
        nombre_cliente (str): nombre del cliente.
        movil (str): número de móvil del cliente.
        fecha_entrada (date): fecha de entrada.
        fecha_salida (date): fecha de salida.
        precio_total (Decimal): precio total calculado al crear o modificar
            la reserva. Se guarda para que no cambie aunque después se
            modifique el precio de alguna habitación.
        habitaciones (ManyToManyField): habitaciones incluidas en la
            reserva, a través del modelo intermedio `Ocupacion`.
    """

    codigo = models.CharField(max_length=10, unique=True, null=True,
                              blank=True)
    """Código identificativo que se entrega al cliente (vacío si la creó
    el propietario)."""
    nombre_cliente = models.CharField(max_length=100)
    """Nombre del cliente."""
    movil = models.CharField(max_length=20)
    """Número de móvil del cliente."""
    fecha_entrada = models.DateField()
    """Fecha de entrada."""
    fecha_salida = models.DateField()
    """Fecha de salida."""
    precio_total = models.DecimalField(max_digits=10, decimal_places=2,
                                       default=Decimal("0"))
    """Precio total, calculado al crear o modificar la reserva."""
    habitaciones = models.ManyToManyField(Habitacion, through="Ocupacion")
    """Habitaciones incluidas en la reserva, a través de `Ocupacion`."""

    class Meta:
        ordering = ["fecha_entrada"]

    def __str__(self):
        """Devuelve el nombre del cliente y las fechas de la reserva."""
        return (f"{self.nombre_cliente} "
                f"({self.fecha_entrada} - {self.fecha_salida})")

    def clean(self):
        """Comprueba las condiciones que solo dependen de la reserva.

        Comprueba que la fecha de salida es posterior a la de entrada y que
        no existe otra reserva con el mismo móvil en fechas que se solapen.
        Las comprobaciones que dependen de las habitaciones se hacen en
        `reservas.forms.BaseOcupacionFormSet.clean`.

        Raises:
            ValidationError: si alguna de las condiciones no se cumple.
        """
        if not (self.fecha_entrada and self.fecha_salida):
            return
        if self.fecha_salida <= self.fecha_entrada:
            raise ValidationError(
                "La fecha de salida debe ser posterior a la de entrada.")
        solapadas = Reserva.objects.filter(
            movil=self.movil,
            fecha_entrada__lt=self.fecha_salida,
            fecha_salida__gt=self.fecha_entrada,
        ).exclude(pk=self.pk)
        if solapadas.exists():
            raise ValidationError(
                "Ya existe una reserva con ese móvil en esas fechas.")


class Ocupacion(models.Model):
    """Habitación incluida en una reserva, con su número de ocupantes.

    Es el modelo intermedio de la relación muchos a muchos entre `Reserva`
    y `Habitacion`.

    Attributes:
        reserva (Reserva): reserva a la que pertenece.
        habitacion (Habitacion): habitación reservada.
        num_ocupantes (int): número de personas que ocupan la habitación.
    """

    reserva = models.ForeignKey(Reserva, on_delete=models.CASCADE)
    """Reserva a la que pertenece."""
    # PROTECT impide borrar una habitación que forma parte de una reserva
    habitacion = models.ForeignKey(Habitacion, on_delete=models.PROTECT)
    """Habitación reservada."""
    num_ocupantes = models.PositiveIntegerField()
    """Número de personas que ocupan la habitación."""

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["reserva", "habitacion"],
                                    name="habitacion_unica_por_reserva"),
        ]

    def __str__(self):
        """Devuelve la habitación y su número de ocupantes."""
        return f"{self.habitacion} ({self.num_ocupantes} ocupantes)"
