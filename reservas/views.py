"""Vistas de la aplicación de gestión de reservas.

Cada función atiende una petición del navegador y devuelve la página de
respuesta (`HttpResponse`). Las vistas de gestión de habitaciones y el
listado de reservas solo están disponibles para el propietario, que debe
haber iniciado sesión. El cliente accede a su reserva con su código.
"""

import secrets
from decimal import Decimal

from django.contrib import auth, messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import Http404
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from send import SendAbstractionImpl

from .forms import HabitacionForm, OcupacionFormSet, ReservaForm
from .models import Habitacion, Reserva

# Número máximo de habitaciones que admite el hotel
MAX_HABITACIONES = 100

# Criterios de ordenación permitidos en los listados
ORDENES_HABITACIONES = {
    "identificador": "identificador",
    "ocupantes": "max_ocupantes",
    "precio": "precio_noche",
}
ORDENES_RESERVAS = {
    "nombre": "nombre_cliente",
    "movil": "movil",
    "entrada": "fecha_entrada",
    "salida": "fecha_salida",
}

# Clave de la sesión donde se guarda la reserva a la que ha accedido el
# cliente con su código
SESION_RESERVA = "reserva_cliente"

# Prefijo internacional que se añade a los móviles guardados sin él
PREFIJO_PAIS = "34"


def _obtener_habitacion(habitacion_id):
    """Devuelve la habitación con la clave primaria indicada.

    Args:
        habitacion_id (int): clave primaria de la habitación.

    Returns:
        Habitacion: la habitación encontrada.

    Raises:
        Http404: si no existe ninguna habitación con esa clave.
    """
    try:
        return Habitacion.objects.get(id=habitacion_id)
    except Habitacion.DoesNotExist:
        raise Http404("La habitación no existe")


def _obtener_reserva(request, reserva_id):
    """Devuelve una reserva si quien hace la petición puede acceder a ella.

    Puede acceder el propietario, si ha iniciado sesión, o el cliente que
    ha accedido antes a esa reserva con su código.

    Args:
        request (HttpRequest): petición recibida.
        reserva_id (int): clave primaria de la reserva.

    Returns:
        Reserva: la reserva encontrada.

    Raises:
        Http404: si la reserva no existe o no se puede acceder a ella.
    """
    es_cliente = request.session.get(SESION_RESERVA) == reserva_id
    if not (request.user.is_authenticated or es_cliente):
        raise Http404("La reserva no existe")
    try:
        return Reserva.objects.get(id=reserva_id)
    except Reserva.DoesNotExist:
        raise Http404("La reserva no existe")


def _esta_reservada(habitacion):
    """Indica si una habitación forma parte de alguna reserva.

    Args:
        habitacion (Habitacion): habitación que se comprueba.

    Returns:
        bool: ``True`` si y solo si existe alguna reserva que incluye
        la habitación.
    """
    return habitacion.ocupacion_set.exists()


def _calcular_precio(reserva):
    """Calcula el precio total de una reserva ya guardada.

    Para cada habitación multiplica su precio por noche por el número de
    noches, y aplica su recargo si hay más de un ocupante.

    Args:
        reserva (Reserva): reserva con sus habitaciones ya guardadas.

    Returns:
        Decimal: precio total de la reserva.
    """
    noches = (reserva.fecha_salida - reserva.fecha_entrada).days
    total = Decimal("0")
    for ocupacion in reserva.ocupacion_set.all():
        habitacion = ocupacion.habitacion
        precio = habitacion.precio_noche * noches
        if ocupacion.num_ocupantes > 1:
            precio += precio * habitacion.recargo / 100
        total += precio
    return total.quantize(Decimal("0.01"))


def _generar_codigo():
    """Genera un código identificativo que no usa ninguna otra reserva.

    Returns:
        str: código de 6 caracteres.
    """
    while True:
        codigo = secrets.token_hex(3).upper()
        if not Reserva.objects.filter(codigo=codigo).exists():
            return codigo


def home_view(request):
    """Muestra la página de inicio de la aplicación.

    Args:
        request (HttpRequest): petición recibida.

    Returns:
        HttpResponse: página de inicio.
    """
    return render(request, "index.html")


def login_view(request):
    """Muestra el formulario de inicio de sesión y autentica al propietario.

    Args:
        request (HttpRequest): petición recibida (GET para mostrar el
            formulario y POST para iniciar la sesión).

    Returns:
        HttpResponse: redirección al inicio si los datos son correctos o el
        formulario con un mensaje de error en caso contrario.
    """
    context = {}
    if request.method == "POST":
        user = auth.authenticate(request,
                                 username=request.POST.get("username"),
                                 password=request.POST.get("password"))
        if user is not None:
            auth.login(request, user)
            return redirect("home")
        context["error"] = "Usuario o contraseña incorrectos."
    return render(request, "login.html", context)


@require_POST
def logout_view(request):
    """Cierra la sesión del propietario.

    Args:
        request (HttpRequest): petición POST recibida.

    Returns:
        HttpResponse: redirección a la página de inicio.
    """
    auth.logout(request)
    return redirect("home")


# --- Habitaciones -----------------------------------------------------


@login_required
def habitaciones_view(request):
    """Muestra el listado de habitaciones ordenado por el criterio elegido.

    El criterio se recibe en el parámetro ``orden`` de la URL
    (``identificador``, ``ocupantes`` o ``precio``).

    Args:
        request (HttpRequest): petición recibida.

    Returns:
        HttpResponse: página con el listado de habitaciones.
    """
    orden = request.GET.get("orden", "identificador")
    campo = ORDENES_HABITACIONES.get(orden, "identificador")
    habitaciones = Habitacion.objects.order_by(campo)
    context = {"habitaciones": habitaciones, "orden": orden}
    return render(request, "habitaciones.html", context)


@login_required
def crear_habitacion_view(request):
    """Muestra el formulario de nueva habitación y la guarda al enviarlo.

    No se permite crear más de `MAX_HABITACIONES` habitaciones.

    Args:
        request (HttpRequest): petición recibida (GET para mostrar el
            formulario y POST para guardarlo).

    Returns:
        HttpResponse: redirección al listado si la habitación se guarda o
        el formulario con los errores en caso contrario.
    """
    if request.method == "POST":
        form = HabitacionForm(request.POST)
        if Habitacion.objects.count() >= MAX_HABITACIONES:
            form.add_error(None, "No se pueden crear más habitaciones "
                                 f"(máximo {MAX_HABITACIONES}).")
        elif form.is_valid():
            form.save()
            return redirect("habitaciones")
    else:
        form = HabitacionForm()
    context = {"form": form, "titulo": "Nueva habitación"}
    return render(request, "form_habitacion.html", context)


@login_required
def editar_habitacion_view(request, habitacion_id):
    """Muestra el formulario con los datos de una habitación y la modifica.

    Args:
        request (HttpRequest): petición recibida (GET para mostrar el
            formulario y POST para guardar los cambios).
        habitacion_id (int): clave primaria de la habitación.

    Returns:
        HttpResponse: redirección al listado si los cambios se guardan o
        el formulario con los errores en caso contrario.
    """
    habitacion = _obtener_habitacion(habitacion_id)
    if request.method == "POST":
        form = HabitacionForm(request.POST, instance=habitacion)
        if form.is_valid():
            form.save()
            return redirect("habitaciones")
    else:
        form = HabitacionForm(instance=habitacion)
    context = {"form": form, "titulo": "Modificar habitación"}
    return render(request, "form_habitacion.html", context)


@login_required
@require_POST
def eliminar_habitacion_view(request, habitacion_id):
    """Elimina una habitación si no forma parte de ninguna reserva.

    Args:
        request (HttpRequest): petición POST enviada tras confirmar la
            eliminación.
        habitacion_id (int): clave primaria de la habitación.

    Returns:
        HttpResponse: redirección al listado si se elimina o el listado con
        un mensaje de error si la habitación está reservada.
    """
    habitacion = _obtener_habitacion(habitacion_id)
    if _esta_reservada(habitacion):
        context = {
            "habitaciones": Habitacion.objects.all(),
            "error": f"No se puede eliminar la habitación {habitacion}: "
                     "tiene reservas.",
        }
        return render(request, "habitaciones.html", context)
    habitacion.delete()
    return redirect("habitaciones")


# --- Reservas ---------------------------------------------------------


@login_required
def reservas_view(request):
    """Muestra al propietario el listado de reservas ordenado.

    El criterio se recibe en el parámetro ``orden`` de la URL (``nombre``,
    ``movil``, ``entrada`` o ``salida``).

    Args:
        request (HttpRequest): petición recibida.

    Returns:
        HttpResponse: página con el listado de reservas.
    """
    orden = request.GET.get("orden", "entrada")
    campo = ORDENES_RESERVAS.get(orden, "fecha_entrada")
    reservas = Reserva.objects.order_by(campo)
    context = {"reservas": reservas, "orden": orden}
    return render(request, "reservas.html", context)


@require_POST
def acceso_codigo_view(request):
    """Permite al cliente acceder a su reserva con su código.

    Args:
        request (HttpRequest): petición POST con el código en el campo
            ``codigo``.

    Returns:
        HttpResponse: el detalle de la reserva si el código existe o la
        página de inicio con un mensaje de error en caso contrario.
    """
    codigo = request.POST.get("codigo", "").strip().upper()
    try:
        reserva = Reserva.objects.get(codigo=codigo)
    except Reserva.DoesNotExist:
        context = {"error": "El código no corresponde a ninguna reserva."}
        return render(request, "index.html", context)
    request.session[SESION_RESERVA] = reserva.id
    return render(request, "detalle_reserva.html", {"reserva": reserva})


def detalle_reserva_view(request, reserva_id):
    """Muestra el detalle de una reserva.

    Args:
        request (HttpRequest): petición recibida.
        reserva_id (int): clave primaria de la reserva.

    Returns:
        HttpResponse: página con los datos de la reserva.
    """
    reserva = _obtener_reserva(request, reserva_id)
    return render(request, "detalle_reserva.html", {"reserva": reserva})


def _guardar_reserva(request, reserva=None):
    """Muestra y procesa el formulario para crear o modificar una reserva.

    La validación de ``is_valid()`` ejecuta las comprobaciones de
    `reservas.models.Reserva.clean` y de
    `reservas.forms.BaseOcupacionFormSet.clean`. Si todo es correcto, se
    guardan la reserva y sus habitaciones, y se calcula el precio total.
    Las reservas nuevas que crea un cliente reciben un código.

    Args:
        request (HttpRequest): petición recibida.
        reserva (Reserva): reserva que se modifica, o ``None`` para crear
            una nueva.

    Returns:
        HttpResponse: la página de confirmación si la reserva se guarda o
        el formulario con los errores en caso contrario.
    """
    nueva = reserva is None
    if request.method == "POST":
        form = ReservaForm(request.POST, instance=reserva)
        form_valido = form.is_valid()
        # El formset usa las fechas de la reserva que ha rellenado el form
        formset = OcupacionFormSet(request.POST, instance=form.instance)
        if formset.is_valid() and form_valido:
            with transaction.atomic():
                reserva = form.save(commit=False)
                if nueva and not request.user.is_authenticated:
                    reserva.codigo = _generar_codigo()
                reserva.save()
                formset.instance = reserva
                formset.save()
                reserva.precio_total = _calcular_precio(reserva)
                reserva.save()
            if not request.user.is_authenticated:
                request.session[SESION_RESERVA] = reserva.id
            context = {"reserva": reserva, "nueva": nueva}
            return render(request, "confirmacion.html", context)
    else:
        form = ReservaForm(instance=reserva)
        formset = OcupacionFormSet(instance=reserva or Reserva())
    titulo = "Nueva reserva" if nueva else "Modificar reserva"
    context = {"form": form, "formset": formset, "titulo": titulo,
               "reserva": reserva}
    return render(request, "form_reserva.html", context)


def crear_reserva_view(request):
    """Muestra el formulario de nueva reserva y la guarda si es correcta.

    Args:
        request (HttpRequest): petición recibida (GET para mostrar el
            formulario y POST para guardarlo).

    Returns:
        HttpResponse: la página de confirmación si la reserva se guarda o
        el formulario con los errores en caso contrario.
    """
    return _guardar_reserva(request)


def editar_reserva_view(request, reserva_id):
    """Muestra el formulario con los datos de una reserva y la modifica.

    Args:
        request (HttpRequest): petición recibida (GET para mostrar el
            formulario y POST para guardar los cambios).
        reserva_id (int): clave primaria de la reserva.

    Returns:
        HttpResponse: la página de confirmación si los cambios se guardan o
        el formulario con los errores en caso contrario.
    """
    reserva = _obtener_reserva(request, reserva_id)
    return _guardar_reserva(request, reserva)


@require_POST
def eliminar_reserva_view(request, reserva_id):
    """Elimina una reserva junto con sus habitaciones.

    Args:
        request (HttpRequest): petición POST enviada tras confirmar la
            eliminación.
        reserva_id (int): clave primaria de la reserva.

    Returns:
        HttpResponse: redirección al listado de reservas si es el
        propietario, o a la página de inicio si es el cliente.
    """
    reserva = _obtener_reserva(request, reserva_id)
    reserva.delete()
    messages.success(request, "La reserva se ha eliminado.")
    if request.user.is_authenticated:
        return redirect("reservas")
    request.session.pop(SESION_RESERVA, None)
    return redirect("home")


def _telefono_internacional(movil):
    """Devuelve el móvil solo con dígitos y con el prefijo internacional.

    Los móviles españoles se guardan con 9 cifras; para enviar el mensaje
    se les añade el prefijo ``34``. Si ya traen prefijo se dejan igual.

    Args:
        movil (str): móvil tal como está guardado en la reserva.

    Returns:
        str: móvil con prefijo internacional (p. ej. ``34600123456``).
    """
    digitos = "".join(c for c in movil if c.isdigit())
    if len(digitos) == 9:
        digitos = PREFIJO_PAIS + digitos
    return digitos


def _mensaje_reserva(reserva):
    """Construye el texto con los datos de la reserva que se envía al cliente.

    Args:
        reserva (Reserva): reserva que se va a enviar.

    Returns:
        str: mensaje con las fechas, las habitaciones y el precio total.
    """
    lineas = [
        f"Hola {reserva.nombre_cliente}, estos son los datos de tu reserva "
        "en el hotel rural:",
        f"Entrada: {reserva.fecha_entrada:%d/%m/%Y}",
        f"Salida: {reserva.fecha_salida:%d/%m/%Y}",
    ]
    for ocupacion in reserva.ocupacion_set.all():
        lineas.append(f"Habitación {ocupacion.habitacion.identificador}: "
                      f"{ocupacion.num_ocupantes} ocupante(s)")
    lineas.append(f"Precio total: {reserva.precio_total} €")
    if reserva.codigo:
        lineas.append(f"Código de la reserva: {reserva.codigo}")
    return "\n".join(lineas)


@require_POST
def enviar_reserva_view(request, reserva_id):
    """Envía los datos de una reserva al móvil del cliente.

    Pueden enviarla el propietario, si ha iniciado sesión, o el cliente que
    ha accedido antes a su reserva con el código identificativo (lo
    comprueba `_obtener_reserva`).

    Usa el patrón Bridge: crea un `SendAbstractionImpl` con el medio
    escogido en el formulario (WhatsApp, Telegram o consola) y devuelve la
    respuesta que genera su método `send`.

    Args:
        request (HttpRequest): petición POST con el campo ``method``.
        reserva_id (int): identificador de la reserva que se envía.

    Returns:
        HttpResponse: redirección a WhatsApp o Telegram, o de vuelta a la
        página de origen si el envío es por consola.
    """
    reserva = _obtener_reserva(request, reserva_id)
    sender = SendAbstractionImpl(request, request.POST.get("method"))
    return sender.send(_telefono_internacional(reserva.movil),
                       _mensaje_reserva(reserva))
