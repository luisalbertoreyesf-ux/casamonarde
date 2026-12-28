from django.db import connection
from django.http import HttpResponse
from django.urls import include, path


def salud(request):
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1")
    return HttpResponse("ok", content_type="text/plain")


urlpatterns = [
    path("", include("web.urls")),
    path("panel/", include("panel.urls")),
    path("salud/", salud, name="salud"),
]
