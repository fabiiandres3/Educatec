import logging
import re
import secrets
from urllib.parse import urlencode
from email import message_from_bytes
from email.header import decode_header, make_header
from email.utils import parseaddr
import smtplib

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.core.mail import EmailMessage
from django.core.validators import validate_email
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_GET

from apps.user import decorators
from apps.user.models import Usuario
from apps.soporte.models import SolicitudSoporte


@login_required
def solicitud_soporte(request):
    if request.method == "POST":
        destino = request.POST.get("next", "")
    else:
        destino = request.GET.get("next", "") or request.META.get("HTTP_REFERER", "")
    next_url = destino if url_has_allowed_host_and_scheme(
        destino,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ) else ""
    asunto = ""
    mensaje = ""
    errores = {"correo": "", "asunto": "", "mensaje": "", "general": []}
    referencia_enviada = ""

    if request.method == "GET" and request.GET.get("enviado") == "1":
        referencia = request.GET.get("referencia", "")
        if re.fullmatch(r"[A-F0-9]{8}", referencia):
            referencia_enviada = referencia

    if request.method == "POST":
        asunto = request.POST.get("asunto", "").strip().replace("\r", " ").replace("\n", " ")
        mensaje = request.POST.get("mensaje", "").strip()
        correo_solicitante = (request.user.email or "").strip()
        if not correo_solicitante:
            errores["correo"] = "Completa un correo electrónico en tu perfil antes de solicitar soporte."
        else:
            try:
                validate_email(correo_solicitante)
            except ValidationError:
                errores["correo"] = "El correo de tu perfil no tiene un formato válido. Actualízalo antes de solicitar soporte."
        if len(asunto) < 4 or len(asunto) > 120:
            errores["asunto"] = "Escribe un asunto de entre 4 y 120 caracteres."
        if len(mensaje) < 10 or len(mensaje) > 5000:
            errores["mensaje"] = "Describe el problema con entre 10 y 5000 caracteres."

        if not any((errores["correo"], errores["asunto"], errores["mensaje"])):
            rol = request.user.rol.nombre if request.user.rol else "Sin rol"
            nombre = request.user.get_full_name() or request.user.username
            solicitud = SolicitudSoporte.objects.create(
                solicitante=request.user,
                nombre_solicitante=nombre,
                correo_solicitante=correo_solicitante,
                rol_solicitante=rol,
                asunto=asunto,
                mensaje=mensaje,
            )
            administradores = Usuario.objects.filter(
                rol__nombre__iexact="administrador",
                is_active=True,
            ).exclude(email__isnull=True).exclude(email__exact="").values_list("email", flat=True)
            correos_administradores = {correo.strip() for correo in administradores if correo and correo.strip()}
            buzon_soporte = (getattr(settings, "EMAIL_HOST_USER", "") or "").strip()
            contrasena_correo = getattr(settings, "EMAIL_HOST_PASSWORD", "")
            destinatarios = correos_administradores | ({buzon_soporte} if buzon_soporte else set())
            destinatarios.add(correo_solicitante)

            if not correos_administradores:
                errores["general"].append("No hay administradores con un correo válido para recibir solicitudes.")
            else:
                referencia = secrets.token_hex(4).upper()
                asunto_correo = f"[Soporte Educatec #{referencia}] {asunto}"

                cuerpo = (
                    f"Solicitud de soporte recibida desde Educatec.\n\n"
                    f"Referencia: {referencia}\n"
                    f"Asunto: {asunto}\n"
                    f"Solicitante: {nombre}\n"
                    f"Correo: {correo_solicitante}\n"
                    f"Rol: {rol}\n"
                    f"Usuario: {request.user.username}\n\n"
                    f"Mensaje:\n{mensaje}\n\n"
                    f"Solicitud interna: #{solicitud.pk}\n"
                )
                correo_principal = buzon_soporte
                correo = EmailMessage(
                    subject=asunto_correo,
                    body=cuerpo,
                    from_email=settings.DEFAULT_FROM_EMAIL or buzon_soporte,
                    to=[correo_principal],
                    bcc=sorted(destinatarios - {correo_principal}, key=str.casefold),
                    reply_to=[correo_solicitante],
                    headers={"X-Educatec-Support": "1"},
                )

                try:
                    correo.send(fail_silently=False)
                    messages.success(request, "Reporte enviado correctamente.")
                    query = {"enviado": "1", "referencia": referencia}
                    if next_url:
                        query["next"] = next_url
                    return redirect(f"{reverse('solicitud_soporte')}?{urlencode(query)}")
                except Exception:
                    logging.getLogger(__name__).exception("No se pudo enviar una solicitud de soporte.")
                    errores["general"].append("No se pudo enviar la solicitud. Inténtalo de nuevo más tarde.")

    try:
        correo_solicitante
    except NameError:
        correo_solicitante = (request.user.email or "").strip()
    try:
        validate_email(correo_solicitante)
        correo_es_valido = True
    except ValidationError:
        correo_es_valido = False

    return render(request, "soporte/solicitud_soporte.html", {
        "next_url": next_url,
        "asunto": asunto,
        "mensaje": mensaje,
        "correo_solicitante": correo_solicitante,
        "correo_es_valido": correo_es_valido,
        "errores": errores,
        "referencia_enviada": referencia_enviada,
    })


@require_GET
@decorators.rol_requerido("administrador")
def notificaciones_correo_admin(request):
    solicitudes = SolicitudSoporte.objects.all()
    emails = [
        {
            "subject": solicitud.asunto,
            "sender": f"{solicitud.nombre_solicitante} <{solicitud.correo_solicitante}>",
            "date": solicitud.creada.isoformat(),
            "message": solicitud.mensaje,
            "role": solicitud.rol_solicitante,
            "unread": False,
        }
        for solicitud in solicitudes[:20]
    ]
    return JsonResponse({
        "connected": True,
        "unread_count": solicitudes.count(),
        "emails": emails,
        "gmail_url": "",
    })
