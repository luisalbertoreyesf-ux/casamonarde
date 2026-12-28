from django import forms
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm


class ConEstilo:
    """Aplica las clases de Bootstrap a los campos del formulario."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for nombre, campo in self.fields.items():
            error = " is-invalid" if self.is_bound and nombre in self.errors else ""
            campo.widget.attrs["class"] = f"form-control{error}"


class IngresoForm(ConEstilo, AuthenticationForm):
    error_messages = {
        "invalid_login": "El usuario o la contraseña no son correctos.",
        "inactive": "El usuario o la contraseña no son correctos.",
    }


class CodigoForm(ConEstilo, forms.Form):
    codigo = forms.CharField(
        label="Código",
        max_length=20,
        widget=forms.TextInput(
            attrs={"autocomplete": "one-time-code", "autofocus": True}
        ),
    )


class CambioClaveForm(ConEstilo, PasswordChangeForm):
    pass
