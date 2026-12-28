from django.contrib.auth.models import Group, Permission
from django.urls import reverse

from cuentas.modulos import MODULOS, ROL_ADMINISTRADOR
from cuentas.tests.base import PanelTestCase


class PermisosTests(PanelTestCase):
    def test_menu_muestra_solo_los_modulos_permitidos(self):
        usuario = self.crear_usuario()
        usuario.user_permissions.add(Permission.objects.get(codename="modulo_bodega"))
        self.ingresar(usuario)
        respuesta = self.client.get(reverse("panel:inicio"))
        self.assertContains(respuesta, "Bodega")
        self.assertNotContains(respuesta, "Egresos")
        self.assertNotContains(respuesta, reverse("panel:accesos"))

    def test_sin_permiso_avisa_y_vuelve_al_inicio(self):
        self.ingresar(self.crear_usuario())
        respuesta = self.client.get(reverse("panel:accesos"), follow=True)
        self.assertRedirects(respuesta, reverse("panel:inicio"))
        self.assertContains(respuesta, "No tienes permiso")

    def test_rol_administrador_ve_todos_los_modulos(self):
        usuario = self.crear_usuario()
        usuario.groups.add(Group.objects.get(name=ROL_ADMINISTRADOR))
        self.ingresar(usuario)
        respuesta = self.client.get(reverse("panel:inicio"))
        for modulo in MODULOS:
            self.assertContains(respuesta, modulo.nombre)
        self.assertEqual(self.client.get(reverse("panel:accesos")).status_code, 200)

    def test_cuenta_creada_por_comando_es_administradora(self):
        usuario = self.crear_administrador()
        self.assertEqual(usuario.rol, ROL_ADMINISTRADOR)
        self.ingresar(usuario)
        self.assertEqual(self.client.get(reverse("panel:accesos")).status_code, 200)
