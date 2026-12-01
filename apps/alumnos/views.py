from django.contrib import messages
from datetime import date

from django.shortcuts import render, redirect, get_object_or_404
from django.db import transaction
from django.utils import timezone
from apps.user.models import Usuario, Roles
from apps.alumnos.models import Alumnos, AcudienteAlumno
from apps.user.forms import EditarUsuarioForm
from apps.alumnos.forms import AlumnoForm, AcudienteAlumnoForm
from apps.user import decorators
from apps.tareas.models import (
    Tareas,
    Imagen,
    ArchivoTarea,
    Video,
    Pregunta,
    RespuestaAlumno,
    Calificacion,
    OpcionesRespuesta,
    RespuestaCorrecta,
)

from apps.tareas.forms import TareasForm
from apps.tareas.services import Crear_preguntas


@decorators.rol_requerido("administrador")
def administrar_acudientes(request):
    relacion_form = AcudienteAlumnoForm(prefix="relacion")

    if request.method == "POST":
        accion = request.POST.get("accion")

        if accion == "crear_relacion":
            relacion_form = AcudienteAlumnoForm(request.POST, prefix="relacion")
            if relacion_form.is_valid():
                with transaction.atomic():
                    relacion_form.save()
                messages.success(request, "Acudiente relacionado con el alumno correctamente.")
                return redirect("administrar_acudientes")

    relaciones = AcudienteAlumno.objects.select_related(
        "acudiente__usuario", "alumno__usuario", "alumno__curso"
    ).order_by("acudiente__usuario__last_name", "alumno__usuario__last_name")
    acudientes = Usuario.objects.filter(rol__nombre__iexact="acudiente").select_related(
        "rol"
    ).prefetch_related(
        "acudiente__relaciones_alumnos__alumno__usuario"
    ).order_by("last_name", "first_name")

    return render(request, "admin/acudientes/acudientes.html", {
        "acudientes": acudientes,
        "usuarios_para_roles": acudientes,
        "roles_para_edicion": Roles.objects.exclude(nombre__iexact="acudiente").order_by("nombre"),
        "rol_origen_cambio": "acudiente",
        "relaciones": relaciones,
        "relacion_form": relacion_form,
        "editar_relacion_form": AcudienteAlumnoForm(prefix="editar"),
        "puede_relacionar": acudientes.exists() and Alumnos.objects.exists(),
        "acudientes_activos": acudientes.filter(is_active=True).count(),
    })


@decorators.rol_requerido("administrador")
def editar_relacion_acudiente(request, relacion_id):
    relacion = get_object_or_404(AcudienteAlumno, pk=relacion_id)
    if request.method == "POST":
        form = AcudienteAlumnoForm(request.POST, instance=relacion, prefix="editar")
        if form.is_valid():
            with transaction.atomic():
                form.save()
            messages.success(request, "La relación entre acudiente y alumno se actualizó correctamente.")
        else:
            messages.error(request, "No se pudo actualizar la relación. Revisa los datos e inténtalo de nuevo.")
    return redirect("administrar_acudientes")

@decorators.rol_requerido("administrador")
def eliminar_relacion_acudiente(request, relacion_id):
    relacion = get_object_or_404(AcudienteAlumno, pk=relacion_id)
    if request.method == "POST":
        relacion.delete()
        messages.success(request, "Se eliminó la relación entre acudiente y alumno.")
    return redirect("administrar_acudientes")

# Create your views here.


@decorators.rol_requerido("administrador")
def Listar_alumnos(request):
    alumnos = Alumnos.objects.filter(usuario__rol__nombre__iexact="alumno").select_related(
        "usuario__rol",
        "curso"
    ).order_by(
        "usuario__last_name",
        "usuario__first_name",
        "usuario__documento"
    )
    return render(request, 'admin/alumnos/alumnos.html', {
        "alumnos": alumnos,
        "usuarios_para_roles": Usuario.objects.filter(rol__nombre__iexact="alumno").select_related("rol").order_by("last_name", "first_name", "username"),
        "roles_para_edicion": Roles.objects.exclude(nombre__iexact="alumno").order_by("nombre"),
        "rol_origen_cambio": "alumno",
        "alumnos_con_curso": alumnos.filter(curso__isnull=False).count(),
        "alumnos_sin_curso": alumnos.filter(curso__isnull=True).count(),
    })


@decorators.rol_requerido("administrador")
def Editar_alumno(request, alumno_id):

    alumno = get_object_or_404(
        Alumnos,
        usuario_id=alumno_id
    )

    usuario = alumno.usuario
    datos_iniciales = {
        "fecha_nacimiento": usuario.fecha_nacimiento or alumno.fecha_nacimiento,
        "telefono": usuario.telefono or alumno.telefono,
        "direccion": usuario.direccion or alumno.direccion,
    }

    if request.method == "POST":

        usuario_form = EditarUsuarioForm(
            request.POST,
            instance=usuario,
            initial=datos_iniciales,
        )

        alumno_form = AlumnoForm(
            request.POST,
            instance=alumno
        )

        if usuario_form.is_valid() and alumno_form.is_valid():

            nuevo_curso = alumno_form.cleaned_data.get("curso")
            if nuevo_curso and nuevo_curso.pk != alumno.curso_id:
                rol = usuario.rol
                if not rol or rol.nombre.strip().casefold() != "alumno":
                    messages.error(
                        request,
                        "Solo las cuentas con rol Alumno pueden asignarse a un curso."
                    )
                    return render(
                        request,
                        "admin/alumnos/editar_alumno.html",
                        {
                            "usuario_form": usuario_form,
                            "alumno_form": alumno_form,
                        },
                    )

            # Verificar si se está asignando un curso
            if nuevo_curso:

                cantidad_alumnos = Alumnos.objects.filter(
                    curso=nuevo_curso
                ).exclude(
                    pk=alumno.pk
                ).count()

                if cantidad_alumnos >= 32:

                    messages.error(
                        request,
                        f"El curso {nuevo_curso.nombre} ya alcanzó "
                        "el límite máximo de 32 alumnos."
                    )

                    return render(
                        request,
                        "admin/alumnos/editar_alumno.html",
                        {
                            "usuario_form": usuario_form,
                            "alumno_form": alumno_form,
                        },
                    )

            usuario_actualizado = usuario_form.save()
            alumno_form.save()
            alumno.fecha_nacimiento = usuario_actualizado.fecha_nacimiento
            alumno.telefono = usuario_actualizado.telefono
            alumno.direccion = usuario_actualizado.direccion
            alumno.save(update_fields=["fecha_nacimiento", "telefono", "direccion"])

            messages.success(
                request,
                "Alumno actualizado correctamente."
            )

            return redirect("listar_alumnos")

    else:

        usuario_form = EditarUsuarioForm(
            instance=usuario,
            initial=datos_iniciales,
        )

        alumno_form = AlumnoForm(
            instance=alumno
        )

    return render(
        request,
        "admin/alumnos/editar_alumno.html",
        {
            "usuario_form": usuario_form,
            "alumno_form": alumno_form,
        },
    )


@decorators.rol_requerido("administrador")
def Eliminar_alumno(request, alumno_id):
    alumno = get_object_or_404(
        Alumnos,
        usuario_id=alumno_id
    )

    if request.method == "POST":
        nombre_alumno = alumno.usuario.get_full_name() or alumno.usuario.documento
        alumno.usuario.delete()
        messages.success(request, f"Alumno {nombre_alumno} eliminado correctamente.")

        return redirect("listar_alumnos")

    return render(
        request,
        "admin/alumnos/eliminar_alumno.html",
        {
            "alumno": alumno,
        },
    )



@decorators.rol_requerido("alumno")
def listar_tareas_alumno(request):

    # =====================================================
    # OBTENER ALUMNO
    # =====================================================

    alumno = get_object_or_404(
        Alumnos,
        usuario=request.user
    )

    # =====================================================
    # OBTENER CURSO
    # =====================================================

    curso = alumno.curso

    # =====================================================
    # SI NO TIENE CURSO
    # =====================================================

    if not curso:

        return render(
            request,
            "paneles/alumnos/tareas/listar_tareas_alumno.html",
            {
                "tareas": [],
                "curso": None,
                "total_tareas": 0,
                "tareas_entregadas": 0,
                "tareas_pendientes": 0,
                "tareas_por_vencer": 0,
            }
        )

    # =====================================================
    # OBTENER TAREAS DEL CURSO
    # =====================================================

    tareas = list(
        Tareas.objects
        .filter(
            curso=curso,
            activa=True
        )
        .prefetch_related(
            "preguntas"
        )
        .order_by(
            "-fecha_creacion"
        )
    )

    # =====================================================
    # DETERMINAR SI CADA TAREA ESTÁ ENTREGADA
    # =====================================================

    tareas_entregadas = 0
    tareas_pendientes = 0

    for tarea in tareas:

        # -------------------------------------------------
        # TOTAL DE PREGUNTAS
        # -------------------------------------------------

        total_preguntas = tarea.preguntas.count()

        # -------------------------------------------------
        # SI NO TIENE PREGUNTAS
        # -------------------------------------------------

        if total_preguntas == 0:

            tarea.entregada = False
            tarea.respuestas_count = 0
            tarea.total_preguntas = 0
            tarea.progreso_porcentaje = 0

            tareas_pendientes += 1

            continue

        # -------------------------------------------------
        # RESPUESTAS DEL ALUMNO PARA ESTA TAREA
        # -------------------------------------------------

        respuestas_count = (
            RespuestaAlumno.objects
            .filter(
                alumno=request.user,
                pregunta__tarea=tarea
            )
            .values("pregunta_id")
            .distinct()
            .count()
        )

        # -------------------------------------------------
        # GUARDAR DATOS PARA EL TEMPLATE
        # -------------------------------------------------

        tarea.respuestas_count = respuestas_count
        tarea.total_preguntas = total_preguntas
        tarea.progreso_porcentaje = round(respuestas_count / total_preguntas * 100)

        # -------------------------------------------------
        # DETERMINAR ESTADO
        # -------------------------------------------------

        if respuestas_count >= total_preguntas:

            tarea.entregada = True

            tareas_entregadas += 1

        else:

            tarea.entregada = False

            tareas_pendientes += 1

    hoy = timezone.localdate()
    for tarea in tareas:
        tarea.dias_para_entrega = (
            (tarea.fecha_entrega - hoy).days if tarea.fecha_entrega else None
        )
        tarea.esta_vencida = bool(
            not tarea.entregada
            and tarea.dias_para_entrega is not None
            and tarea.dias_para_entrega < 0
        )
        tarea.vence_pronto = bool(
            not tarea.entregada
            and tarea.dias_para_entrega is not None
            and 0 <= tarea.dias_para_entrega <= 3
        )

        if tarea.entregada:
            tarea.estado_tarea = "delivered"
            tarea.estado_etiqueta = "Entregada"
            tarea.urgencia_orden = 4
        elif tarea.esta_vencida:
            tarea.estado_tarea = "overdue"
            tarea.estado_etiqueta = "Vencida"
            tarea.urgencia_orden = 0
        elif tarea.dias_para_entrega == 0:
            tarea.estado_tarea = "due-today"
            tarea.estado_etiqueta = "Vence hoy"
            tarea.urgencia_orden = 1
        elif tarea.vence_pronto:
            tarea.estado_tarea = "due-soon"
            tarea.estado_etiqueta = "Vence pronto"
            tarea.urgencia_orden = 1
        elif tarea.dias_para_entrega is None:
            tarea.estado_tarea = "no-date"
            tarea.estado_etiqueta = "Sin fecha"
            tarea.urgencia_orden = 3
        else:
            tarea.estado_tarea = "pending"
            tarea.estado_etiqueta = "Pendiente"
            tarea.urgencia_orden = 2

    def prioridad_tarea(tarea):
        dias = tarea.dias_para_entrega
        fecha_creacion = tarea.fecha_creacion.toordinal() if tarea.fecha_creacion else 0
        if tarea.esta_vencida:
            return (0, abs(dias), -fecha_creacion)
        if tarea.vence_pronto:
            return (1, dias, -fecha_creacion)
        if not tarea.entregada and dias is not None:
            return (2, dias, -fecha_creacion)
        if not tarea.entregada:
            return (3, 0, -fecha_creacion)
        return (4, 0, -fecha_creacion)

    tareas.sort(key=prioridad_tarea)
    tareas_por_vencer = sum(1 for tarea in tareas if tarea.vence_pronto)

    # =====================================================
    # CONTADORES
    # =====================================================

    total_tareas = len(tareas)

    # =====================================================
    # RENDER
    # =====================================================

    return render(
        request,
        "paneles/alumnos/tareas/listar_tareas_alumno.html",
        {
            "tareas": tareas,
            "curso": curso,

            "total_tareas": total_tareas,
            "tareas_entregadas": tareas_entregadas,
            "tareas_pendientes": tareas_pendientes,
            "tareas_por_vencer": tareas_por_vencer,
        }
    )


@decorators.rol_requerido("alumno")
def responder_tarea(request, tarea_id):

    tarea = get_object_or_404(
        Tareas,
        id=tarea_id
    )

    # =====================================================
    # VERIFICAR SI LA TAREA ESTÁ HABILITADA
    # =====================================================

    if not tarea.activa:

        messages.error(
            request,
            "Esta tarea está actualmente deshabilitada."
        )

        return redirect(
            "listar_tareas_alumno"
        )

    # =====================================================
    # OBTENER ALUMNO
    # =====================================================

    alumno = get_object_or_404(
        Alumnos,
        usuario=request.user
    )

    if not tarea.curso_id or tarea.curso_id != alumno.curso_id:
        messages.error(request, "Esta tarea no pertenece a tu curso.")
        return redirect("listar_tareas_alumno")

    preguntas = tarea.preguntas.prefetch_related(
        "opciones"
    ).all()

    # =====================================================
    # GUARDAR RESPUESTA
    # =====================================================

    if request.method == "POST":

        pregunta_id = request.POST.get(
            "pregunta_id"
        )

        pregunta = get_object_or_404(
            Pregunta,
            id=pregunta_id,
            tarea=tarea
        )

        # =================================================
        # VERIFICAR SI YA RESPONDIÓ
        # =================================================

        respuesta_existente = (
            RespuestaAlumno.objects
            .filter(
                alumno=request.user,
                pregunta=pregunta
            )
            .first()
        )

        if respuesta_existente:

            messages.warning(
                request,
                "Ya respondiste esta pregunta."
            )

            return redirect(
                "responder_tarea_alumno",
                tarea_id=tarea.id
            )

        # =================================================
        # CREAR RESPUESTA
        # =================================================

        respuesta = RespuestaAlumno(
            alumno=request.user,
            pregunta=pregunta
        )

        # =================================================
        # RESPUESTA ABIERTA
        # =================================================

        if pregunta.tipo == "texto":

            respuesta_texto = request.POST.get(
                "respuesta_texto",
                ""
            ).strip()

            if not respuesta_texto:

                messages.error(
                    request,
                    "Debes escribir una respuesta."
                )

                return redirect(
                    "responder_tarea_alumno",
                    tarea_id=tarea.id
                )

            respuesta.respuesta_texto = respuesta_texto

        # =================================================
        # PREGUNTA DE OPCIÓN MÚLTIPLE
        # =================================================

        elif pregunta.tipo == "opcion":

            opcion_id = request.POST.get(
                "opcion_seleccionada"
            )

            if not opcion_id:

                messages.error(
                    request,
                    "Debes seleccionar una opción."
                )

                return redirect(
                    "responder_tarea_alumno",
                    tarea_id=tarea.id
                )

            opcion = get_object_or_404(
                OpcionesRespuesta,
                id=opcion_id,
                pregunta=pregunta
            )

            respuesta.opcion_seleccionada = opcion

            # =============================================
            # CALIFICACIÓN AUTOMÁTICA
            # =============================================

            respuesta.es_correcta = opcion.es_correcta

            if opcion.es_correcta:

                respuesta.nota_obtenida = pregunta.puntaje

            else:

                respuesta.nota_obtenida = 0

            respuesta.calificada = True

        # =================================================
        # GUARDAR RESPUESTA
        # =================================================

        respuesta.save()

        messages.success(
            request,
            "Respuesta enviada correctamente."
        )

        return redirect(
            "responder_tarea_alumno",
            tarea_id=tarea.id
        )

    # =====================================================
    # OBTENER RESPUESTAS DEL ALUMNO
    # =====================================================

    respuestas_alumno = (
        RespuestaAlumno.objects
        .filter(
            alumno=request.user,
            pregunta__in=preguntas
        )
        .select_related(
            "pregunta",
            "opcion_seleccionada"
        )
    )

    # =====================================================
    # CREAR DICCIONARIO DE RESPUESTAS
    # =====================================================

    respuestas_por_pregunta = {
        respuesta.pregunta_id: respuesta
        for respuesta in respuestas_alumno
    }

    # =====================================================
    # PREPARAR DATOS PARA EL TEMPLATE
    # =====================================================

    preguntas_data = []

    for pregunta in preguntas:

        respuesta = respuestas_por_pregunta.get(
            pregunta.id
        )

        preguntas_data.append({
            "pregunta": pregunta,
            "respuesta": respuesta,
        })

    total_preguntas = len(preguntas_data)
    preguntas_respondidas = sum(
        1 for item in preguntas_data if item["respuesta"]
    )
    preguntas_por_responder = max(total_preguntas - preguntas_respondidas, 0)
    porcentaje_progreso = (
        round(preguntas_respondidas / total_preguntas * 100)
        if total_preguntas else 0
    )

    # =====================================================
    # MOSTRAR PÁGINA
    # =====================================================

    return render(
        request,
        "paneles/alumnos/tareas/responder_tarea_alumno.html",
        {
            "tarea": tarea,
            "alumno": alumno,
            "preguntas": preguntas_data,
            "total_preguntas": total_preguntas,
            "preguntas_respondidas": preguntas_respondidas,
            "preguntas_por_responder": preguntas_por_responder,
            "porcentaje_progreso": porcentaje_progreso,
        }
    )



def respuesta_alumnos(request, tarea_id):

    docente = get_object_or_404(
        Docente,
        usuario=request.user
    )

    tarea = get_object_or_404(
        Tareas,
        id=tarea_id
    )

    # Verificar que el docente tenga acceso
    if docente.curso not in tarea.cursos.all():
        messages.error(
            request,
            "No tienes permiso para ver esta tarea."
        )

        return redirect("listar_tareas_docentes")

    # Obtener alumnos que respondieron
    alumnos_ids = (
        RespuestaAlumno.objects
        .filter(
            pregunta__tarea=tarea
        )
        .values_list(
            "alumno_id",
            flat=True
        )
        .distinct()
    )

    alumnos = Usuario.objects.filter(
        id__in=alumnos_ids
    )

    return render(
        request,
        "paneles/docentes/tareas/respuesta_alumnos.html",
        {
            "tarea": tarea,
            "alumnos": alumnos,
        }
    )
