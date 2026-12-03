from django.contrib.auth import get_user_model
from django.contrib.auth.management.commands.createsuperuser import (
    Command as DjangoCreateSuperuserCommand,
)
from django.core.management.base import CommandError
from django.db import DEFAULT_DB_ALIAS, transaction

from apps.user.models import Roles


class Command(DjangoCreateSuperuserCommand):
    """Create a Django superuser and assign a selectable Educatec role."""

    def add_arguments(self, parser):
        super().add_arguments(parser)
        parser.add_argument(
            "--rol",
            dest="rol_id",
            type=int,
            help="ID del rol que se asignará al superusuario.",
        )

    def handle(self, *args, **options):
        database = options.get("database") or DEFAULT_DB_ALIAS
        rol = self._seleccionar_rol(
            database=database,
            rol_id=options.get("rol_id"),
            interactivo=options.get("interactive", True),
        )

        usuario_model = get_user_model()
        usuarios_existentes = set(
            usuario_model._default_manager.using(database).values_list("pk", flat=True)
        )

        with transaction.atomic(using=database):
            super().handle(*args, **options)
            usuario = (
                usuario_model._default_manager.using(database)
                .filter(is_superuser=True)
                .exclude(pk__in=usuarios_existentes)
                .order_by("-pk")
                .first()
            )
            if usuario is None:
                raise CommandError("No se pudo identificar el superusuario recién creado.")

            usuario.rol = rol
            usuario.save(using=database, update_fields=["rol"])

        self.stdout.write(self.style.SUCCESS(f"Rol asignado: {rol.nombre}"))

    def _seleccionar_rol(self, database, rol_id, interactivo):
        roles = list(Roles.objects.using(database).order_by("nombre"))
        if not roles:
            roles = Roles.objects.using(database).bulk_create(
                [
                    Roles(nombre=nombre)
                    for nombre in (
                        "Administrador",
                        "Docente",
                        "Alumno",
                        "Acudiente",
                        "Usuario",
                    )
                ]
            )

        if rol_id is not None:
            for rol in roles:
                if rol.pk == rol_id:
                    return rol
            raise CommandError(f"No existe un rol con ID {rol_id}.")

        if not interactivo:
            opciones = ", ".join(f"{rol.pk}: {rol.nombre}" for rol in roles)
            raise CommandError(
                "Con --noinput debes especificar --rol ID. Roles disponibles: "
                f"{opciones}"
            )

        self.stdout.write("Selecciona el rol del superusuario:")
        for indice, rol in enumerate(roles, start=1):
            self.stdout.write(f"  {indice}. {rol.nombre}")

        while True:
            seleccion = input("Número del rol: ").strip()
            if seleccion.isdigit() and 1 <= int(seleccion) <= len(roles):
                return roles[int(seleccion) - 1]
            self.stderr.write("Selecciona un número de la lista.")
