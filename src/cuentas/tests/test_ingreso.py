from datetime import timedelta
from io import StringIO

from axes.models import AccessAttempt
from django.core.management import call_command
from django.test import override_settings
from django.urls import get_resolver, reverse
from django.utils import timezone
from django_otp.plugins.otp_static.models import StaticToken
from django_otp.plugins.otp_totp.models import TOTPDevice

from cuentas import segundo_factor
from cuentas.middleware import SIN_SESION
from cuentas.models import RegistroAcceso

from .base import CLAVE, PanelTestCase

Evento = RegistroAcceso.Evento


class SinSesionTests(PanelTestCase):
    def test_todas_las_rutas_del_panel_piden_ingreso(self):
        rutas = {
            nombre
            for nombre in get_resolver().namespace_dict["panel"][1].reverse_dict
            if isinstance(nombre, str)
        }
        self.assertIn("inicio", rutas)
        for nombre in rutas - SIN_SESION:
            with self.subTest(nombre):
                respuesta = self.client.get(reverse(f"panel:{nombre}"))
                self.assertEqual(respuesta.status_code, 302)
                self.assertTrue(respuesta.url.startswith(reverse("panel:ingresar")))

    def test_no_existe_el_administrador_de_django(self):
        self.assertEqual(self.client.get("/admin/").status_code, 404)


class ContrasenaTests(PanelTestCase):
    def test_solo_contrasena_no_basta(self):
        self.activar_factor(self.crear_usuario())
        self.poner_clave()
        respuesta = self.client.get(reverse("panel:cuenta"))
        self.assertRedirects(
            respuesta,
            reverse("panel:segundo_factor") + "?next=%2Fpanel%2Fcuenta%2F",
        )

    def test_mismo_mensaje_si_el_usuario_no_existe(self):
        self.crear_usuario()
        mensaje = "El usuario o la contraseña no son correctos."
        self.assertContains(self.poner_clave(clave="otra"), mensaje)
        self.assertContains(self.poner_clave("nadie"), mensaje)

    def test_cuenta_inactiva_no_ingresa(self):
        self.crear_usuario(is_active=False)
        self.assertEqual(self.poner_clave().status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_quinto_error_bloquea_incluso_con_la_clave_correcta(self):
        self.crear_usuario()
        for _ in range(4):
            self.assertEqual(self.poner_clave(clave="mala").status_code, 200)
        self.assertContains(
            self.poner_clave(clave="mala"), "Cuenta bloqueada", status_code=429
        )
        self.assertEqual(self.poner_clave().status_code, 429)
        self.assertTrue(RegistroAcceso.objects.filter(evento=Evento.BLOQUEO).exists())

    def test_el_bloqueo_termina_a_los_30_minutos_aunque_insistan(self):
        self.crear_usuario()
        for _ in range(5):
            self.poner_clave(clave="mala")
        AccessAttempt.objects.update(
            attempt_time=timezone.now() - timedelta(minutes=29)
        )
        self.assertEqual(self.poner_clave().status_code, 429)
        AccessAttempt.objects.update(
            attempt_time=timezone.now() - timedelta(minutes=31)
        )
        self.assertEqual(self.poner_clave().status_code, 302)

    def test_no_redirige_a_otro_sitio(self):
        self.crear_usuario()
        respuesta = self.poner_clave(next="https://otro.example/")
        self.assertEqual(respuesta.url, reverse("panel:inicio"))


class SegundoFactorTests(PanelTestCase):
    def test_primer_ingreso_activa_y_entrega_codigos(self):
        usuario = self.crear_usuario()
        self.poner_clave()
        respuesta = self.client.get(reverse("panel:inicio"), follow=True)
        self.assertContains(respuesta, "Activa el segundo factor")
        self.assertContains(respuesta, "data:image/svg+xml")

        dispositivo = TOTPDevice.objects.get(user=usuario)
        self.assertFalse(dispositivo.confirmed)
        respuesta = self.client.post(
            reverse("panel:activar_segundo_factor"),
            {"codigo": self.codigo(dispositivo)},
        )
        self.assertContains(respuesta, "Guarda tus códigos")
        self.assertEqual(len(respuesta.context["codigos"]), 10)
        self.assertEqual(self.client.get(reverse("panel:inicio")).status_code, 200)

    def test_no_se_puede_reemplazar_el_factor_solo_con_la_clave(self):
        usuario = self.crear_usuario()
        self.activar_factor(usuario)
        self.poner_clave()
        respuesta = self.client.get(reverse("panel:activar_segundo_factor"))
        self.assertRedirects(respuesta, reverse("panel:segundo_factor"))
        self.assertEqual(TOTPDevice.objects.filter(user=usuario).count(), 1)

    def test_codigo_correcto_vuelve_a_la_pagina_pedida(self):
        dispositivo = self.activar_factor(self.crear_usuario())
        self.poner_clave()
        respuesta = self.client.post(
            reverse("panel:segundo_factor"),
            {"codigo": self.codigo(dispositivo), "next": reverse("panel:cuenta")},
        )
        self.assertRedirects(respuesta, reverse("panel:cuenta"))

    def test_codigo_no_redirige_a_otro_sitio(self):
        dispositivo = self.activar_factor(self.crear_usuario())
        self.poner_clave()
        respuesta = self.client.post(
            reverse("panel:segundo_factor"),
            {"codigo": self.codigo(dispositivo), "next": "//otro.example/"},
        )
        self.assertRedirects(respuesta, reverse("panel:inicio"))

    def test_codigo_malo_obliga_a_esperar(self):
        dispositivo = self.activar_factor(self.crear_usuario())
        self.poner_clave()
        url = reverse("panel:segundo_factor")
        self.client.post(url, {"codigo": self.codigo_malo(dispositivo)})
        respuesta = self.client.post(url, {"codigo": self.codigo(dispositivo)})
        self.assertContains(respuesta, "El código no es válido")
        self.assertEqual(self.client.get(reverse("panel:inicio")).status_code, 302)

    def test_codigo_de_recuperacion_sirve_una_vez(self):
        usuario = self.crear_usuario()
        self.activar_factor(usuario)
        codigo = segundo_factor.crear_codigos_recuperacion(usuario)[0]
        url = reverse("panel:segundo_factor")
        self.poner_clave()
        self.assertEqual(self.client.post(url, {"codigo": codigo}).status_code, 302)
        self.client.post(reverse("panel:salir"))
        self.poner_clave()
        self.assertEqual(self.client.post(url, {"codigo": codigo}).status_code, 200)

    def test_renovar_codigos_anula_los_anteriores(self):
        usuario = self.crear_usuario()
        self.ingresar(usuario)
        anteriores = set(segundo_factor.crear_codigos_recuperacion(usuario))
        self.client.post(reverse("panel:renovar_codigos"))
        nuevos = set(StaticToken.objects.values_list("token", flat=True))
        self.assertEqual(len(nuevos), 10)
        self.assertFalse(anteriores & nuevos)

    def test_restablecer_por_comando_corta_el_acceso(self):
        self.ingresar(self.crear_usuario())
        call_command("restablecer_segundo_factor", "persona", stdout=StringIO())
        respuesta = self.client.get(reverse("panel:inicio"))
        self.assertTrue(
            respuesta.url.startswith(reverse("panel:activar_segundo_factor"))
        )


class CuentaTests(PanelTestCase):
    def test_salir_cierra_la_sesion(self):
        self.ingresar(self.crear_usuario())
        self.assertEqual(self.client.get(reverse("panel:inicio")).status_code, 200)
        self.client.post(reverse("panel:salir"))
        self.assertEqual(self.client.get(reverse("panel:inicio")).status_code, 302)

    def test_cambiar_clave_exige_12_caracteres(self):
        usuario = self.crear_usuario()
        self.ingresar(usuario)

        def cambiar(nueva):
            datos = {"old_password": CLAVE, "new_password1": nueva}
            self.client.post(
                reverse("panel:cambiar_clave"), datos | {"new_password2": nueva}
            )
            usuario.refresh_from_db()
            return usuario.check_password(nueva)

        self.assertFalse(cambiar("Corta-9x"))
        self.assertTrue(cambiar("copas-y-manteles-7"))
        self.assertEqual(self.client.get(reverse("panel:inicio")).status_code, 200)

    def test_historial_guarda_ingresos_errores_y_ultimo_acceso(self):
        usuario = self.crear_usuario()
        self.poner_clave(clave="mala")
        self.ingresar(usuario)
        eventos = list(
            RegistroAcceso.objects.order_by("id").values_list("evento", flat=True)
        )
        self.assertEqual(
            eventos, [Evento.CONTRASENA_ERROR, Evento.CONTRASENA_OK, Evento.CODIGO_OK]
        )
        usuario.refresh_from_db()
        self.assertIsNotNone(usuario.last_login)

    def test_ip_solo_se_lee_del_proxy_cuando_existe(self):
        def ip_registrada(https):
            with override_settings(HTTPS_ONLY=https):
                self.client.post(
                    reverse("panel:ingresar"),
                    {"username": "nadie", "password": "x"},
                    headers={"x-forwarded-for": "203.0.113.9, 198.51.100.7"},
                )
            return RegistroAcceso.objects.first().ip

        self.assertEqual(ip_registrada(False), "127.0.0.1")
        self.assertEqual(ip_registrada(True), "198.51.100.7")
