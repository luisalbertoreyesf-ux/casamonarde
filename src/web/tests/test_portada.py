from django.test import TestCase, override_settings
from django.urls import reverse


class PortadaTests(TestCase):
    def test_portada_es_publica(self):
        self.assertContains(self.client.get(reverse("web:portada")), "nuevo sitio")

    def test_salud(self):
        self.assertEqual(self.client.get(reverse("salud")).content, b"ok")

    @override_settings(SECURE_SSL_REDIRECT=True)
    def test_https_obligatorio_salvo_el_chequeo_de_salud(self):
        self.assertEqual(self.client.get("/").status_code, 301)
        self.assertEqual(self.client.get("/salud/").status_code, 200)

    def test_buscadores_solo_si_se_habilitan_y_nunca_el_panel(self):
        self.assertIn("X-Robots-Tag", self.client.get("/").headers)
        with override_settings(INDEXABLE=True):
            self.assertNotIn("X-Robots-Tag", self.client.get("/").headers)
            panel = self.client.get(reverse("panel:ingresar")).headers
        self.assertIn("X-Robots-Tag", panel)
        self.assertEqual(panel["Cache-Control"], "no-store")
