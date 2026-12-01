from django import forms
from django.utils import timezone

from apps.user.models import Usuario


class CuentaPerfilForm(forms.ModelForm):
    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        if Usuario.objects.filter(documento__iexact=username).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("Este documento ya está asociado con otra cuenta.")
        return username

    class Meta:
        model = Usuario
        fields = (
            "username", "first_name", "last_name", "fecha_nacimiento",
            "email", "telefono", "direccion",
        )
        widgets = {
            "first_name": forms.TextInput(attrs={"autocomplete": "given-name"}),
            "last_name": forms.TextInput(attrs={"autocomplete": "family-name"}),
            "fecha_nacimiento": forms.DateInput(format="%Y-%m-%d", attrs={
                "type": "date",
                "autocomplete": "bday",
            }),
            "username": forms.TextInput(attrs={"autocomplete": "off"}),
            "email": forms.EmailInput(attrs={"autocomplete": "email"}),
            "telefono": forms.TextInput(attrs={"autocomplete": "tel"}),
            "direccion": forms.TextInput(attrs={"autocomplete": "street-address"}),
        }

    def __init__(self, *args, permitir_editar_documento=False, **kwargs):
        super().__init__(*args, **kwargs)
        if not permitir_editar_documento:
            self.fields["username"].disabled = True
            self.fields["username"].help_text = "Solo un administrador puede cambiar el documento de identidad."
        for field in self.fields.values():
            field.widget.attrs.update({"class": "account-input"})
        self.fields["first_name"].label = "Nombres"
        self.fields["last_name"].label = "Apellidos"
        self.fields["fecha_nacimiento"].label = "Fecha de nacimiento"
        self.fields["username"].label = "Documento de identidad"
        self.fields["email"].label = "Correo electrónico"
        self.fields["telefono"].label = "Teléfono"
        self.fields["direccion"].label = "Dirección"

    def clean_fecha_nacimiento(self):
        if self.add_prefix("fecha_nacimiento") not in self.data:
            fecha = self.initial.get("fecha_nacimiento") or self.instance.fecha_nacimiento
        else:
            fecha = self.cleaned_data.get("fecha_nacimiento")
        if fecha and fecha >= timezone.localdate():
            raise forms.ValidationError("La fecha de nacimiento debe ser anterior a hoy.")
        return fecha
