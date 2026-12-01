import logging

from django.contrib import messages
from django.db import transaction
from django.shortcuts import redirect, render, get_object_or_404
from .forms import EventoForm
from .models import Evento
from django.http import JsonResponse
from django.db.models import F, Q
from django.utils import timezone
from django.urls import reverse
from apps.user.decorators import rol_requerido
from .notifications import notificar_evento

logger = logging.getLogger(__name__)


def _schedule_image_delete(image_field, evento_id):
    """Delete an old object after the database change commits."""
    if not image_field or not image_field.name:
        return

    storage = image_field.storage
    image_name = image_field.name

    def delete_image():
        try:
            storage.delete(image_name)
        except Exception:
            logger.exception(
                "Could not delete event image after database update (event_id=%s, object=%s)",
                evento_id,
                image_name,
            )

    transaction.on_commit(delete_image)


def _image_save_error(evento_id):
    logger.exception("Event save or image upload failed (event_id=%s)", evento_id)
    return JsonResponse({
        "success": False,
        "type": "error",
        "message": "No se pudo guardar la imagen del evento. Revisa la configuración de almacenamiento e inténtalo de nuevo.",
    }, status=500)


# ============================================================
# LISTAR EVENTOS - ADMIN
# ============================================================

@rol_requerido("administrador")
def listar_eventos(request):

    eventos = (
        Evento.objects
        .all()
        .order_by(
            "fecha",
            "hora_inicio"
        )
    )

    return render(
        request,
        "admin/eventos/listar_eventos.html",
        {
            "eventos": eventos,
            "eventos_publicados": eventos.filter(publicado=True).count(),
            "eventos_no_publicados": eventos.filter(publicado=False).count(),
        }
    )


# ============================================================
# CREAR EVENTO
# ============================================================

@rol_requerido("administrador")
def crear_evento(request):

    # =========================================================
    # MOSTRAR FORMULARIO
    # =========================================================

    if request.method == "GET":

        form = EventoForm()

        return render(
            request,
            "admin/eventos/form_evento.html",
            {
                "form": form,
            }
        )

    # =========================================================
    # PROCESAR FORMULARIO
    # =========================================================

    if request.method == "POST":

        form = EventoForm(
            request.POST,
            request.FILES
        )

        if form.is_valid():
            try:
                evento = form.save()
            except Exception:
                return _image_save_error(None)

            avisos_creados, correos_enviados = notificar_evento(request, evento)
            detalle = (
                f" Avisos en la bandeja: {avisos_creados}; correos enviados: {correos_enviados}."
                if evento.publicado else ""
            )
            mensaje = (
                f"El evento '{evento.titulo}' "
                f"se creó correctamente.{detalle}"
            )
            messages.success(request, mensaje)

            return JsonResponse({
                "success": True,
                "type": "success",
                "message": mensaje,
                "avisos_creados": avisos_creados,
                "correos_enviados": correos_enviados,
            })

        # =====================================================
        # ERRORES DEL FORMULARIO
        # =====================================================

        errores = []

        for campo, mensajes in form.errors.items():

            for mensaje in mensajes:

                errores.append(
                    str(mensaje)
                )

        return JsonResponse({
            "success": False,
            "type": "warning",
            "message": " ".join(errores)
        })

    # =========================================================
    # OTROS MÉTODOS
    # =========================================================

    return JsonResponse({
        "success": False,
        "type": "error",
        "message": "Método no permitido."
    }, status=405)


# ============================================================
# EDITAR EVENTO
# ============================================================

@rol_requerido("administrador")
def editar_evento(
    request,
    evento_id
):

    evento = get_object_or_404(
        Evento,
        id=evento_id
    )

    # =========================================================
    # MOSTRAR FORMULARIO
    # =========================================================

    if request.method == "GET":

        form = EventoForm(
            instance=evento
        )

        return render(
            request,
            "admin/eventos/form_evento.html",
            {
                "form": form,
                "evento": evento,
                "editar": True,
            }
        )

    # =========================================================
    # PROCESAR FORMULARIO
    # =========================================================

    if request.method == "POST":

        form = EventoForm(
            request.POST,
            request.FILES,
            instance=evento
        )

        if form.is_valid():
            imagen_anterior = evento.imagen if evento.imagen else None
            estaba_publicado = evento.publicado
            try:
                evento = form.save(commit=False)
                if form.cleaned_data.get("eliminar_imagen") and not request.FILES.get("imagen"):
                    evento.imagen = None
                evento.save()
                form.save_m2m()
            except Exception:
                return _image_save_error(evento.pk)

            if (
                imagen_anterior
                and imagen_anterior.name
                and imagen_anterior.name != (evento.imagen.name if evento.imagen else "")
            ):
                _schedule_image_delete(imagen_anterior, evento.pk)

            if not estaba_publicado and evento.publicado:
                notificar_evento(request, evento)

            mensaje = f"El evento '{evento.titulo}' se actualizó correctamente."
            messages.success(request, mensaje)

            return JsonResponse({
                "success": True,
                "type": "success",
                "message": mensaje,
            })

        # =====================================================
        # ERRORES DEL FORMULARIO
        # =====================================================

        errores = []

        for campo, mensajes in form.errors.items():

            for mensaje in mensajes:

                errores.append(
                    str(mensaje)
                )

        return JsonResponse({
            "success": False,
            "type": "warning",
            "message": " ".join(errores)
        })

    # =========================================================
    # MÉTODO NO PERMITIDO
    # =========================================================

    return JsonResponse({
        "success": False,
        "type": "error",
        "message": "Método no permitido."
    }, status=405)


# ============================================================
# ELIMINAR EVENTO
# ============================================================

@rol_requerido("administrador")
def eliminar_evento(
    request,
    evento_id
):

    if request.method != "POST":
        return JsonResponse({
            "success": False,
            "type": "error",
            "message": "Método no permitido.",
        }, status=405)

    evento = get_object_or_404(
        Evento,
        id=evento_id
    )

    titulo = evento.titulo
    imagen = evento.imagen if evento.imagen else None
    evento_id = evento.pk
    evento.delete()
    _schedule_image_delete(imagen, evento_id)

    return JsonResponse({
        "success": True,
        "type": "success",
        "message": f"El evento '{titulo}' se eliminó correctamente.",
        "evento_id": evento_id,
    })


# ============================================================
# DETALLE DEL EVENTO
# ============================================================

def detalle_evento(
    request,
    id
):

    if request.user.is_authenticated and (
        request.user.is_superuser
        or (
            request.user.rol
            and request.user.rol.nombre.strip().casefold() == "administrador"
        )
    ):
        evento = get_object_or_404(Evento, id=id)
    else:
        audiencias = ["todos"]
        if request.user.is_authenticated and request.user.rol:
            audiencia_por_rol = {
                "alumno": "alumnos",
                "docente": "docentes",
                "acudiente": "acudientes",
            }
            audiencia = audiencia_por_rol.get(
                request.user.rol.nombre.strip().casefold()
            )
            if audiencia:
                audiencias.append(audiencia)
        evento = get_object_or_404(
            Evento.objects.filter(publicado=True, publico__in=audiencias),
            id=id,
        )

    rol_usuario = ""
    if request.user.is_authenticated and request.user.rol:
        rol_usuario = request.user.rol.nombre.strip().casefold()

    rutas_eventos_por_rol = {
        "alumno": "notificaciones",
        "docente": "listar_eventos_docente",
        "acudiente": "dashboard_acudiente",
        "administrador": "listar_eventos",
        "admin": "listar_eventos",
    }
    nombre_ruta_volver = rutas_eventos_por_rol.get(rol_usuario)
    if not nombre_ruta_volver and request.GET.get("origen") == "alumno":
        nombre_ruta_volver = "listar_eventos_alumno"
    volver_url = reverse(nombre_ruta_volver) if nombre_ruta_volver else f"{reverse('index')}#eventos"
    return render(
        request,
        "eventos/detalle_evento_notificacion.html" if request.resolver_match and request.resolver_match.url_name == "detalle_evento_notificacion" else "eventos/detalle_evento.html",
        {
            "evento": evento,
            "volver_url": volver_url,
            "base_template": {
                "alumno": "paneles/alumnos/base.html",
                "docente": "paneles/docentes/base.html",
                "acudiente": "paneles/acudientes/base.html",
                "administrador": "admin/base_admin.html",
                "admin": "admin/base_admin.html",
            }.get(rol_usuario, "base.html"),
        }
    )


# ============================================================
# LISTAR EVENTOS - ALUMNO
# ============================================================

@rol_requerido("alumno")
def listar_eventos_alumno(request):
    ahora = timezone.localtime()
    hoy = timezone.localdate()
    hora_actual = ahora.time()
    visibles = Evento.objects.filter(publicado=True, publico__in=["todos", "alumnos"])

    eventos_proximos = visibles.filter(
        Q(fecha__gt=hoy)
        | Q(fecha=hoy, hora_inicio__isnull=True)
        | Q(fecha=hoy, hora_inicio__gte=hora_actual)
        | Q(fecha=hoy, hora_inicio__lt=hora_actual, hora_fin__gte=hora_actual)
    ).order_by("fecha", F("hora_inicio").asc(nulls_last=True), "pk")
    eventos_pasados = visibles.filter(
        Q(fecha__lt=hoy)
        | Q(fecha=hoy, hora_inicio__lt=hora_actual, hora_fin__isnull=True)
        | Q(fecha=hoy, hora_inicio__lt=hora_actual, hora_fin__lt=hora_actual)
    ).order_by("-fecha", F("hora_inicio").desc(nulls_last=True), "-pk")

    for evento in eventos_proximos:
        evento.dias_restantes = (evento.fecha - hoy).days
        evento.es_hoy = evento.dias_restantes == 0
        evento.en_curso = bool(
            evento.es_hoy
            and evento.hora_inicio
            and evento.hora_inicio <= hora_actual
            and (evento.hora_fin is None or evento.hora_fin > hora_actual)
        )

    return render(
        request,
        "admin/eventos/eventos_alumnos.html",
        {
            "eventos_proximos": eventos_proximos,
            "eventos_pasados": eventos_pasados,
            "tipos_evento": Evento.TIPOS_EVENTO,
        }
    )


# ============================================================
# LISTAR EVENTOS - DOCENTE
# ============================================================

@rol_requerido("docente")
def listar_eventos_docente(request):

    eventos = (
        Evento.objects
        .filter(
            publico__in=["todos", "docentes"],
            publicado=True
        )
        .order_by(
            "fecha",
            "hora_inicio"
        )
    )

    return render(
        request,
        "admin/eventos/eventos_docente.html",
        {
            "eventos": eventos,
        }
    )
