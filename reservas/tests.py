"""Pruebas de la aplicación de gestión de reservas.

Pruebas unitarias de caja negra (particiones de equivalencia) de las vistas
que gestionan la persistencia de habitaciones:

* `HabitacionesCreacionTest`: `crear_habitacion_view`.
* `HabitacionesEdicionTest`: `editar_habitacion_view`.
* `HabitacionesEliminacionTest`: `eliminar_habitacion_view`.

Prueba de sistema de volumen (análisis de valores límite):

* `ReservasVolumenTest`: creación de 0, 1, 100.000 y 100.001 reservas.

Prueba de sistema de sobrecarga:

* `HabitacionesSobrecargaTest`: creación de habitaciones con descripciones
  cada vez más largas.

Cada test indica en su docstring el caso de prueba y las clases de
equivalencia que cubre (ver el apartado de pruebas de la documentación).

Los tests más largos (casos de 100.000 y 100.001 reservas, que tardan
alrededor de media hora cada uno, y la sobrecarga sin límite de tamaño de
petición, que agota la memoria del ordenador) solo se ejecutan si se define
la variable de entorno ``PRUEBAS_LARGAS``. En PowerShell::

    $env:PRUEBAS_LARGAS=1
    python manage.py test reservas.tests.ReservasVolumenTest -v 2
"""

import datetime
import os
import time
from pathlib import Path
from unittest import mock, skipUnless
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.validators import MaxLengthValidator
from django.test import TestCase, override_settings
from django.urls import reverse

from .forms import HabitacionForm
from .models import Habitacion, Ocupacion, Reserva

# Datos de una habitación que cumplen todas las clases válidas
DATOS_VALIDOS = {
    "identificador": "H1",
    "descripcion": "Habitación doble con vistas",
    "max_ocupantes": "2",
    "precio_noche": "50.00",
    "recargo": "10.00",
}


def crear_habitacion(identificador="H0", descripcion="Habitación existente",
                     max_ocupantes=2, precio_noche="40.00", recargo="5.00"):
    """Crea una habitación directamente en la base de datos.

    Returns:
        Habitacion: la habitación creada.
    """
    return Habitacion.objects.create(
        identificador=identificador, descripcion=descripcion,
        max_ocupantes=max_ocupantes, precio_noche=Decimal(precio_noche),
        recargo=Decimal(recargo))


class HabitacionesTestBase(TestCase):
    """Datos y utilidades comunes a las pruebas de habitaciones."""

    @classmethod
    def setUpTestData(cls):
        """Crea el usuario del propietario."""
        cls.username = "propietario"
        cls.password = "clave"
        User.objects.create_user(username=cls.username,
                                 password=cls.password)

    def setUp(self):
        """Inicia la sesión del propietario antes de cada test."""
        self.client.login(username=self.username, password=self.password)

    @staticmethod
    def datos(**cambios):
        """Devuelve los datos válidos con los cambios indicados."""
        datos = dict(DATOS_VALIDOS)
        datos.update(cambios)
        return datos


class HabitacionesCreacionTest(HabitacionesTestBase):
    """Casos de prueba de `crear_habitacion_view`.

    Resultado esperado SI: la habitación se guarda en la base de datos y se
    redirige al listado. NO: no se guarda y se vuelve a mostrar el
    formulario.
    """

    def comprobar_creada(self, datos):
        """Envía el formulario y comprueba que la habitación se ha creado."""
        respuesta = self.client.post(reverse("crear_habitacion"), datos)
        self.assertRedirects(respuesta, reverse("habitaciones"))
        habitacion = Habitacion.objects.get(
            identificador=datos["identificador"])
        self.assertEqual(habitacion.descripcion, datos["descripcion"])
        self.assertEqual(habitacion.max_ocupantes,
                         int(datos["max_ocupantes"]))
        self.assertEqual(habitacion.precio_noche,
                         Decimal(datos["precio_noche"]))
        self.assertEqual(habitacion.recargo, Decimal(datos["recargo"]))

    def comprobar_no_creada(self, datos):
        """Envía el formulario y comprueba que no se ha creado nada."""
        antes = Habitacion.objects.count()
        respuesta = self.client.post(reverse("crear_habitacion"), datos)
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(Habitacion.objects.count(), antes)

    # Clases válidas
    def test_c01_valida(self):
        """Caso 1: todos los datos válidos. Clases 1-7."""
        self.comprobar_creada(self.datos())

    # Clases no válidas
    def test_c02_identificador_vacio(self):
        """Caso 2: identificador vacío. Clase 8."""
        self.comprobar_no_creada(self.datos(identificador=""))

    def test_c03_identificador_largo(self):
        """Caso 3: identificador de 21 caracteres. Clase 9."""
        self.comprobar_no_creada(self.datos(identificador="H" * 21))

    def test_c04_identificador_repetido(self):
        """Caso 4: ya existe una habitación con ese identificador. Clase 10."""
        crear_habitacion(identificador="H1")
        self.comprobar_no_creada(self.datos(identificador="H1"))

    def test_c05_descripcion_vacia(self):
        """Caso 5: descripción vacía. Clase 11."""
        self.comprobar_no_creada(self.datos(descripcion=""))

    def test_c06_descripcion_larga(self):
        """Caso 6: descripción de 201 caracteres. Clase 12."""
        self.comprobar_no_creada(self.datos(descripcion="d" * 201))

    def test_c07_ocupantes_cero(self):
        """Caso 7: máximo de ocupantes 0. Clase 13."""
        self.comprobar_no_creada(self.datos(max_ocupantes="0"))

    def test_c08_ocupantes_no_entero(self):
        """Caso 8: máximo de ocupantes no entero ("2.5"). Clase 14."""
        self.comprobar_no_creada(self.datos(max_ocupantes="2.5"))

    def test_c09_precio_cero(self):
        """Caso 9: precio por noche 0. Clase 15."""
        self.comprobar_no_creada(self.datos(precio_noche="0"))

    def test_c10_precio_no_numerico(self):
        """Caso 10: precio por noche no numérico ("abc"). Clase 16."""
        self.comprobar_no_creada(self.datos(precio_noche="abc"))

    def test_c11_precio_tres_decimales(self):
        """Caso 11: precio por noche con 3 decimales. Clase 17."""
        self.comprobar_no_creada(self.datos(precio_noche="50.123"))

    def test_c12_precio_demasiado_alto(self):
        """Caso 12: precio por noche de 1.000.000 €. Clase 18."""
        self.comprobar_no_creada(self.datos(precio_noche="1000000"))

    def test_c13_recargo_negativo(self):
        """Caso 13: recargo -5 %. Clase 19."""
        self.comprobar_no_creada(self.datos(recargo="-5"))

    def test_c14_recargo_mayor_100(self):
        """Caso 14: recargo 150 %. Clase 20."""
        self.comprobar_no_creada(self.datos(recargo="150"))

    def test_c15_recargo_no_numerico(self):
        """Caso 15: recargo no numérico ("abc"). Clase 21."""
        self.comprobar_no_creada(self.datos(recargo="abc"))

    def test_c16_maximo_habitaciones(self):
        """Caso 16: ya hay 100 habitaciones. Clase 22."""
        Habitacion.objects.bulk_create(
            Habitacion(identificador=f"X{i}", descripcion="d",
                       max_ocupantes=1, precio_noche=Decimal("10"),
                       recargo=Decimal("0"))
            for i in range(100))
        self.comprobar_no_creada(self.datos())


class HabitacionesEdicionTest(HabitacionesTestBase):
    """Casos de prueba de `editar_habitacion_view`.

    Resultado esperado SI: la habitación se actualiza en la base de datos y
    se redirige al listado. NO: la habitación no cambia.
    """

    def setUp(self):
        """Inicia sesión y crea la habitación que se va a modificar."""
        super().setUp()
        self.habitacion = crear_habitacion()

    def editar(self, habitacion_id, datos):
        """Envía el formulario de modificación de la habitación indicada."""
        return self.client.post(
            reverse("editar_habitacion", args=[habitacion_id]), datos)

    def comprobar_no_modificada(self, respuesta, codigo=200):
        """Comprueba la respuesta y que la habitación no ha cambiado."""
        self.assertEqual(respuesta.status_code, codigo)
        habitacion = Habitacion.objects.get(pk=self.habitacion.pk)
        self.assertEqual(habitacion.identificador, "H0")
        self.assertEqual(habitacion.descripcion, "Habitación existente")
        self.assertEqual(habitacion.max_ocupantes, 2)
        self.assertEqual(habitacion.precio_noche, Decimal("40.00"))
        self.assertEqual(habitacion.recargo, Decimal("5.00"))

    def comprobar_campo_no_valido(self, **cambios):
        """Envía datos con un campo no válido y comprueba que no cambia."""
        respuesta = self.editar(self.habitacion.pk, self.datos(**cambios))
        self.comprobar_no_modificada(respuesta)

    # Clases válidas
    def test_e01_valida(self):
        """Caso 1: habitación existente y datos válidos. Clases 1-8."""
        respuesta = self.editar(self.habitacion.pk, self.datos())
        self.assertRedirects(respuesta, reverse("habitaciones"))
        habitacion = Habitacion.objects.get(pk=self.habitacion.pk)
        self.assertEqual(habitacion.identificador, "H1")
        self.assertEqual(habitacion.descripcion,
                         "Habitación doble con vistas")
        self.assertEqual(habitacion.max_ocupantes, 2)
        self.assertEqual(habitacion.precio_noche, Decimal("50.00"))
        self.assertEqual(habitacion.recargo, Decimal("10.00"))

    # Clases no válidas
    def test_e02_id_negativo(self):
        """Caso 2: habitacion_id = -1. Clase 9."""
        respuesta = self.client.post("/habitaciones/-1/editar/",
                                     self.datos())
        self.comprobar_no_modificada(respuesta, codigo=404)

    def test_e03_identificador_vacio(self):
        """Caso 3: identificador vacío. Clase 10."""
        self.comprobar_campo_no_valido(identificador="")

    def test_e04_identificador_largo(self):
        """Caso 4: identificador de 21 caracteres. Clase 11."""
        self.comprobar_campo_no_valido(identificador="H" * 21)

    def test_e05_identificador_repetido(self):
        """Caso 5: identificador de otra habitación. Clase 12."""
        crear_habitacion(identificador="H1")
        self.comprobar_campo_no_valido(identificador="H1")

    def test_e06_descripcion_vacia(self):
        """Caso 6: descripción vacía. Clase 13."""
        self.comprobar_campo_no_valido(descripcion="")

    def test_e07_descripcion_larga(self):
        """Caso 7: descripción de 201 caracteres. Clase 14."""
        self.comprobar_campo_no_valido(descripcion="d" * 201)

    def test_e08_ocupantes_cero(self):
        """Caso 8: máximo de ocupantes 0. Clase 15."""
        self.comprobar_campo_no_valido(max_ocupantes="0")

    def test_e09_ocupantes_no_entero(self):
        """Caso 9: máximo de ocupantes no entero ("2.5"). Clase 16."""
        self.comprobar_campo_no_valido(max_ocupantes="2.5")

    def test_e10_precio_cero(self):
        """Caso 10: precio por noche 0. Clase 17."""
        self.comprobar_campo_no_valido(precio_noche="0")

    def test_e11_precio_no_numerico(self):
        """Caso 11: precio por noche no numérico ("abc"). Clase 18."""
        self.comprobar_campo_no_valido(precio_noche="abc")

    def test_e12_precio_tres_decimales(self):
        """Caso 12: precio por noche con 3 decimales. Clase 19."""
        self.comprobar_campo_no_valido(precio_noche="50.123")

    def test_e13_precio_demasiado_alto(self):
        """Caso 13: precio por noche de 1.000.000 €. Clase 20."""
        self.comprobar_campo_no_valido(precio_noche="1000000")

    def test_e14_recargo_negativo(self):
        """Caso 14: recargo -5 %. Clase 21."""
        self.comprobar_campo_no_valido(recargo="-5")

    def test_e15_recargo_mayor_100(self):
        """Caso 15: recargo 150 %. Clase 22."""
        self.comprobar_campo_no_valido(recargo="150")

    def test_e16_recargo_no_numerico(self):
        """Caso 16: recargo no numérico ("abc"). Clase 23."""
        self.comprobar_campo_no_valido(recargo="abc")

    def test_e17_no_existe(self):
        """Caso 17: no existe habitación con ese id. Clase 24."""
        respuesta = self.editar(self.habitacion.pk + 1000, self.datos())
        self.comprobar_no_modificada(respuesta, codigo=404)


class HabitacionesEliminacionTest(HabitacionesTestBase):
    """Casos de prueba de `eliminar_habitacion_view`.

    Resultado esperado SI: la habitación se elimina de la base de datos y se
    redirige al listado. NO: la habitación sigue existiendo.
    """

    def setUp(self):
        """Inicia sesión y crea la habitación que se va a eliminar."""
        super().setUp()
        self.habitacion = crear_habitacion()

    # Clases válidas
    def test_b01_valida(self):
        """Caso 1: existe la habitación y no tiene reservas. Clases 1-3."""
        respuesta = self.client.post(
            reverse("eliminar_habitacion", args=[self.habitacion.pk]))
        self.assertRedirects(respuesta, reverse("habitaciones"))
        self.assertFalse(
            Habitacion.objects.filter(pk=self.habitacion.pk).exists())

    # Clases no válidas
    def test_b02_id_negativo(self):
        """Caso 2: habitacion_id = -1. Clase 4."""
        respuesta = self.client.post("/habitaciones/-1/eliminar/")
        self.assertEqual(respuesta.status_code, 404)
        self.assertEqual(Habitacion.objects.count(), 1)

    def test_b03_no_existe(self):
        """Caso 3: no existe habitación con ese id. Clase 5."""
        respuesta = self.client.post(
            reverse("eliminar_habitacion", args=[self.habitacion.pk + 1000]))
        self.assertEqual(respuesta.status_code, 404)
        self.assertEqual(Habitacion.objects.count(), 1)

    def test_b04_con_reservas(self):
        """Caso 4: la habitación forma parte de una reserva. Clase 6."""
        reserva = Reserva.objects.create(
            nombre_cliente="Ana", movil="612345678",
            fecha_entrada=datetime.date(2031, 5, 1),
            fecha_salida=datetime.date(2031, 5, 3))
        Ocupacion.objects.create(reserva=reserva, habitacion=self.habitacion,
                                 num_ocupantes=1)
        respuesta = self.client.post(
            reverse("eliminar_habitacion", args=[self.habitacion.pk]))
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "tiene reservas")
        self.assertTrue(
            Habitacion.objects.filter(pk=self.habitacion.pk).exists())


# Los tests largos solo se ejecutan si se define PRUEBAS_LARGAS
PRUEBAS_LARGAS = bool(os.environ.get("PRUEBAS_LARGAS"))
solo_pruebas_largas = skipUnless(
    PRUEBAS_LARGAS, "Prueba larga: define PRUEBAS_LARGAS para ejecutarla")


# --- Prueba de volumen ------------------------------------------------

# Número medio de habitaciones del hotel en la prueba de volumen
NUM_HABITACIONES_VOLUMEN = 50
# Primer día en el que se reparten las reservas
INICIO_VOLUMEN = datetime.date(2030, 1, 1)


class ReservasVolumenTest(HabitacionesTestBase):
    """Prueba de volumen de la creación de reservas.

    Requisito: no se espera que haya más de 100.000 reservas. Valores
    límite: 0, 1, 100.000 y 100.001 reservas, con 50 habitaciones.

    Cada reserva se crea con una petición POST a `crear_reserva_view`. Las
    reservas son de una noche y de una habitación: la reserva ``i`` usa la
    habitación ``i % 50`` el día ``INICIO + i // 50``, de modo que no hay
    solapes (con 50 habitaciones caben 50 reservas por día y hacen falta
    unos 5 años y medio para 100.001 reservas). Cada reserva tiene un móvil
    distinto, así que no coinciden dos reservas con el mismo móvil. Las
    reservas pares tienen 1 ocupante y las impares 2, para comprobar
    también el recargo.
    """

    @classmethod
    def setUpTestData(cls):
        """Crea el usuario del propietario y las 50 habitaciones."""
        super().setUpTestData()
        cls.habitaciones = [
            crear_habitacion(identificador=f"V{k:02d}",
                             descripcion=f"Habitación {k}", max_ocupantes=2,
                             precio_noche=f"{40 + k}.00", recargo="10.00")
            for k in range(NUM_HABITACIONES_VOLUMEN)]

    @staticmethod
    def datos_reserva(i, habitacion):
        """Datos del formulario de la reserva número ``i``."""
        entrada = INICIO_VOLUMEN + datetime.timedelta(
            days=i // NUM_HABITACIONES_VOLUMEN)
        return {
            "nombre_cliente": f"Cliente {i}",
            "movil": str(600000000 + i),
            "fecha_entrada": entrada.isoformat(),
            "fecha_salida": (entrada + datetime.timedelta(days=1)).isoformat(),
            "ocupacion_set-TOTAL_FORMS": "1",
            "ocupacion_set-INITIAL_FORMS": "0",
            "ocupacion_set-MIN_NUM_FORMS": "1",
            "ocupacion_set-MAX_NUM_FORMS": "1000",
            "ocupacion_set-0-habitacion": str(habitacion.pk),
            "ocupacion_set-0-num_ocupantes": str(1 + i % 2),
        }

    @staticmethod
    def precio_esperado(i, habitacion):
        """Precio de la reserva número ``i`` (una noche)."""
        precio = habitacion.precio_noche
        if 1 + i % 2 > 1:
            precio += precio * habitacion.recargo / 100
        return precio.quantize(Decimal("0.01"))

    def crear_reservas(self, n):
        """Crea ``n`` reservas mediante peticiones POST y las comprueba.

        Args:
            n (int): número de reservas que se crean.
        """
        inicio = time.perf_counter()
        url = reverse("crear_reserva")
        for i in range(n):
            habitacion = self.habitaciones[i % NUM_HABITACIONES_VOLUMEN]
            respuesta = self.client.post(url, self.datos_reserva(i,
                                                                 habitacion))
            self.assertTemplateUsed(respuesta, "confirmacion.html",
                                    f"No se ha creado la reserva {i}")
        segundos = time.perf_counter() - inicio
        print(f"\n[Volumen] {n} reservas creadas en {segundos:.1f} s",
              flush=True)
        self.comprobar_reservas(n)

    def comprobar_reservas(self, n):
        """Comprueba el número, el importe y la validez de las reservas."""
        # Número de reservas
        self.assertEqual(Reserva.objects.count(), n)
        precios = {h.pk: h for h in self.habitaciones}
        ocupaciones = {}
        for oc in Ocupacion.objects.all():
            ocupaciones.setdefault(oc.reserva_id, []).append(oc)
        ocupadas = set()          # (habitación, día) ya reservados
        moviles = set()           # (móvil, día) ya usados
        for reserva in Reserva.objects.all():
            i = int(reserva.nombre_cliente.split()[1])
            # La salida es posterior a la entrada
            self.assertGreater(reserva.fecha_salida, reserva.fecha_entrada)
            # Al menos una habitación
            lista = ocupaciones.get(reserva.pk, [])
            self.assertGreaterEqual(len(lista), 1)
            for oc in lista:
                habitacion = precios[oc.habitacion_id]
                # No se supera la capacidad
                self.assertLessEqual(oc.num_ocupantes,
                                     habitacion.max_ocupantes)
                # Sin solapes de la misma habitación
                dia = reserva.fecha_entrada
                while dia < reserva.fecha_salida:
                    self.assertNotIn((habitacion.pk, dia), ocupadas)
                    ocupadas.add((habitacion.pk, dia))
                    dia += datetime.timedelta(days=1)
                # Importe esperado
                self.assertEqual(reserva.precio_total,
                                 self.precio_esperado(i, habitacion))
            # Sin dos reservas coincidentes con el mismo móvil
            dia = reserva.fecha_entrada
            while dia < reserva.fecha_salida:
                self.assertNotIn((reserva.movil, dia), moviles)
                moviles.add((reserva.movil, dia))
                dia += datetime.timedelta(days=1)

    def test_v1_cero_reservas(self):
        """Caso 1: 0 reservas. La aplicación funciona correctamente."""
        self.crear_reservas(0)
        self.assertEqual(self.client.get(reverse("reservas")).status_code,
                         200)

    def test_v2_una_reserva(self):
        """Caso 2: 1 reserva. La aplicación funciona correctamente."""
        self.crear_reservas(1)

    @solo_pruebas_largas
    def test_v3_100000_reservas(self):
        """Caso 3: 100.000 reservas. La aplicación funciona correctamente."""
        self.crear_reservas(100000)

    @solo_pruebas_largas
    def test_v4_100001_reservas(self):
        """Caso 4: 100.001 reservas. Puede funcionar, con o sin problemas."""
        self.crear_reservas(100001)


# --- Prueba de sobrecarga ---------------------------------------------

# Fichero donde se registra el último tamaño de descripción probado
FICHERO_SOBRECARGA = Path(__file__).resolve().parent.parent / "sobrecarga.txt"
# Tamaño inicial de la descripción y tamaño a partir del cual se para
TAMANO_INICIAL = 1000
TAMANO_MAXIMO = 2 ** 31


class HabitacionesSobrecargaTest(HabitacionesTestBase):
    """Prueba de sobrecarga de la descripción de una habitación.

    El enunciado supone que la descripción es un ``TextField`` sin límite de
    longitud. Para simularlo sin cambiar la aplicación, durante el test se
    quita el límite de 200 caracteres del formulario y del modelo (la base
    de datos SQLite no comprueba la longitud de los ``varchar``).

    El test crea habitaciones mediante `crear_habitacion_view` con
    descripciones cuya longitud se duplica en cada paso, empezando en 1.000
    caracteres. Antes de cada intento escribe en `FICHERO_SOBRECARGA` el
    tamaño que va a probar y, si la habitación se crea, el tamaño
    conseguido, para que quede registrado aunque el intérprete de Python
    deje de funcionar por falta de memoria.
    """

    def setUp(self):
        """Inicia sesión y quita el límite de longitud de la descripción."""
        super().setUp()
        campo_form = HabitacionForm.base_fields["descripcion"]
        campo_modelo = Habitacion._meta.get_field("descripcion")
        sin_limite = [v for v in campo_form.validators
                      if not isinstance(v, MaxLengthValidator)]
        sin_limite_modelo = [v for v in campo_modelo.validators
                             if not isinstance(v, MaxLengthValidator)]
        for parche in (
                mock.patch.object(campo_form, "max_length", None),
                mock.patch.object(campo_form, "validators", sin_limite),
                mock.patch.object(campo_modelo, "max_length", None),
                mock.patch.dict(campo_modelo.__dict__,
                                {"validators": sin_limite_modelo})):
            parche.start()
            self.addCleanup(parche.stop)

    @staticmethod
    def registrar(texto):
        """Añade una línea al fichero de registro y la escribe en disco."""
        with open(FICHERO_SOBRECARGA, "a", encoding="utf-8") as fichero:
            fichero.write(texto + "\n")
            fichero.flush()

    def intentar(self, n, tamano):
        """Intenta crear la habitación ``n`` con una descripción de
        ``tamano`` caracteres.

        Returns:
            bool: ``True`` si la habitación se ha creado con la descripción
            completa.
        """
        self.registrar(f"Probando {tamano} caracteres")
        datos = self.datos(identificador=f"S{n}", descripcion="x" * tamano)
        try:
            respuesta = self.client.post(reverse("crear_habitacion"), datos)
        except Exception as error:      # pylint: disable=broad-except
            self.registrar(f"  Error con {tamano} caracteres: "
                           f"{type(error).__name__}: {error}")
            return False
        habitacion = Habitacion.objects.filter(identificador=f"S{n}").first()
        if (respuesta.status_code != 302 or habitacion is None
                or len(habitacion.descripcion) != tamano):
            self.registrar(f"  No se crea con {tamano} caracteres "
                           f"(código HTTP {respuesta.status_code})")
            return False
        self.registrar(f"  OK {tamano} caracteres")
        return True

    def buscar_limite(self, titulo):
        """Duplica el tamaño hasta que falla y devuelve el último correcto."""
        self.registrar(f"=== {titulo} ===")
        tamano, ultimo_ok, n = TAMANO_INICIAL, 0, 0
        while tamano <= TAMANO_MAXIMO:
            n += 1
            if not self.intentar(n, tamano):
                break
            ultimo_ok = tamano
            tamano *= 2
        self.registrar(f"Último tamaño correcto: {ultimo_ok} caracteres")
        return ultimo_ok

    def test_s1_configuracion_por_defecto(self):
        """Longitud máxima con la configuración por defecto de Django."""
        FICHERO_SOBRECARGA.unlink(missing_ok=True)
        ultimo_ok = self.buscar_limite("Configuración por defecto")
        self.assertGreater(ultimo_ok, 0)

    @solo_pruebas_largas
    @override_settings(DATA_UPLOAD_MAX_MEMORY_SIZE=None)
    def test_s2_sin_limite_de_peticion(self):
        """Longitud máxima sin el límite de tamaño de las peticiones."""
        ultimo_ok = self.buscar_limite("Sin límite de tamaño de petición")
        self.assertGreater(ultimo_ok, 0)

