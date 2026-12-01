import json
import tempfile
from pathlib import Path

from django.core import serializers
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.alumnos.models import Alumnos
from apps.clases.models import Clases
from apps.cursos.models import Cursos
from apps.docentes.models import AsignacionDocente, Docente
from apps.user.models import Notificacion, Roles, Usuario


class SincronizacionPerfilesUsuarioTests(TestCase):
    def test_guardar_campos_de_cuenta_no_elimina_perfil(self):
        usuario = Usuario.objects.create_user(
            username="docente-campos", email="docente-campos@example.com"
        )
        perfil = Docente.objects.create(usuario=usuario, direccion="DirecciÃ³n")

        usuario.email = "nuevo@example.com"
        usuario.first_name = "Nombre actualizado"
        usuario.set_unusable_password()
        usuario.save()
        usuario.last_login = timezone.now()
        usuario.save(update_fields=["last_login"])

        rol_alumno = Roles.objects.create(nombre="alumno")
        usuario.rol = rol_alumno
        usuario.save(update_fields=["email"])

        self.assertTrue(Docente.objects.filter(pk=perfil.pk).exists())
        self.assertFalse(Alumnos.objects.filter(usuario_id=usuario.pk).exists())

    def test_cambio_explicito_de_rol_conserva_perfil_y_asignaciones(self):
        rol_docente = Roles.objects.create(nombre="docente")
        rol_alumno = Roles.objects.create(nombre="alumno")
        usuario = Usuario.objects.create_user(
            username="transicion", email="transicion@example.com", rol=rol_docente
        )
        perfil_docente = Docente.objects.get(usuario=usuario)
        curso = Cursos.objects.create(nombre="Curso conservado")
        clase = Clases.objects.create(titulo="Materia conservada")
        asignacion = AsignacionDocente.objects.create(
            docente=perfil_docente, curso=curso, clase=clase
        )

        usuario.rol = rol_alumno
        usuario.save(update_fields=["rol"])

        self.assertTrue(Docente.objects.filter(pk=perfil_docente.pk).exists())
        self.assertTrue(AsignacionDocente.objects.filter(pk=asignacion.pk).exists())
        self.assertTrue(Alumnos.objects.filter(usuario=usuario).exists())

    def test_loaddata_no_duplica_perfil_docente(self):
        rol = Roles.objects.create(nombre="docente")
        usuario = Usuario.objects.create_user(
            username="origen-fixture", email="origen-fixture@example.com", rol=rol
        )
        perfil = Docente.objects.get(usuario=usuario)
        perfil.direccion = "Perfil origen"
        perfil.save(update_fields=["direccion"])

        datos = json.loads(serializers.serialize("json", [rol, usuario, perfil]))
        ids = {"rol": 91001, "usuario": 91002, "docente": 91003}
        for objeto in datos:
            if objeto["model"] == "user.roles":
                objeto["pk"] = ids["rol"]
            elif objeto["model"] == "user.usuario":
                objeto["pk"] = ids["usuario"]
                objeto["fields"]["username"] = "fixture-docente"
                objeto["fields"]["documento"] = "fixture-docente"
                objeto["fields"]["email"] = "fixture-docente@example.com"
                objeto["fields"]["rol"] = ids["rol"]
            elif objeto["model"] == "docentes.docente":
                objeto["pk"] = ids["docente"]
                objeto["fields"]["usuario"] = ids["usuario"]

        with tempfile.TemporaryDirectory() as carpeta:
            ruta = Path(carpeta) / "perfiles.json"
            ruta.write_text(json.dumps(datos), encoding="utf-8")
            call_command("loaddata", str(ruta), verbosity=0)

        self.assertEqual(Docente.objects.filter(usuario_id=ids["usuario"]).count(), 1)
        self.assertEqual(
            Docente.objects.get(usuario_id=ids["usuario"]).direccion,
            "Perfil origen",
        )


class NotificacionesViewTests(TestCase):
    def setUp(self):
        self.rol = Roles.objects.create(nombre="alumno")
        self.usuario = Usuario.objects.create_user(
            username="notificaciones-alumno",
            email="notificaciones-alumno@example.com",
            password="test-password",
            rol=self.rol,
        )
        self.client.force_login(self.usuario)

    def test_filtra_y_pagina_notificaciones_con_conteos_completos(self):
        for index in range(13):
            Notificacion.objects.create(
                usuario=self.usuario,
                titulo=f"Aviso nuevo {index}",
                mensaje="Mensaje de prueba",
            )
        Notificacion.objects.create(
            usuario=self.usuario,
            titulo="Aviso leído",
            mensaje="Mensaje de prueba",
            leida=True,
        )

        response = self.client.get(f"{reverse('notificaciones')}?estado=no_leidas")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["total_notificaciones"], 14)
        self.assertEqual(response.context["no_leidas_count"], 13)
        self.assertEqual(response.context["leidas_count"], 1)
        self.assertEqual(response.context["pagina"].paginator.count, 13)
        self.assertEqual(len(response.context["notificaciones"]), 12)
        self.assertContains(response, 'class="student-panel-topbar"')
        self.assertContains(response, "<h1>Notificaciones</h1>", html=True)

    def test_rol_admin_usa_la_barra_administrativa_en_notificaciones(self):
        rol_admin = Roles.objects.create(nombre="admin")
        administrador = Usuario.objects.create_user(
            username="admin-notificaciones",
            email="admin-notificaciones@example.com",
            password="test-password",
            rol=rol_admin,
        )
        self.client.force_login(administrador)

        response = self.client.get(reverse("notificaciones"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.context["base_template"],
            "admin/base_admin.html",
        )
        self.assertContains(response, "<h5>Notificaciones</h5>", html=True)

    def test_marcar_todas_leidas_solo_actualiza_las_del_usuario(self):
        otra_cuenta = Usuario.objects.create_user(
            username="otra-cuenta",
            email="otra-cuenta@example.com",
            password="test-password",
            rol=self.rol,
        )
        propia = Notificacion.objects.create(
            usuario=self.usuario,
            titulo="Aviso propio",
            mensaje="Mensaje de prueba",
        )
        ajena = Notificacion.objects.create(
            usuario=otra_cuenta,
            titulo="Aviso ajeno",
            mensaje="Mensaje de prueba",
        )

        response = self.client.post(
            reverse("notificaciones"),
            {"accion": "todas", "estado": "no_leidas", "pagina": "2"},
        )

        propia.refresh_from_db()
        ajena.refresh_from_db()
        self.assertRedirects(
            response,
            f"{reverse('notificaciones')}?estado=no_leidas&page=2",
            fetch_redirect_response=False,
        )
        self.assertTrue(propia.leida)
        self.assertFalse(ajena.leida)
