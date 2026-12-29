from django.contrib.auth.views import LogoutView
from django.urls import path

from . import views as v

urlpatterns = [
    path("", v.home),
    path("entrar/", v.access),
    path("sair/", LogoutView.as_view()),
    path("export/", v.export),
    path("photo/<int:pk>/", v.photo),
    path("remove/<int:pk>/", v.remove),
    path("buy/<int:pk>/", v.edit, {"page": "closet", "buy": True}),
    path("trip/<int:pk>/", v.trip, name="trip"),
    path("pack/<int:pk>/<int:item>/", v.pack),
    path("cancel/<int:pk>/", v.unschedule),
    path("<str:page>/new/", v.edit),
    path("<str:page>/<int:pk>/", v.edit),
    path("<str:page>/", v.home, name="home"),
]
