from django.urls import path

from . import views

urlpatterns = [
    path("credential/<int:pk>/reveal/", views.reveal_secret, name="credential_reveal"),
    path("credential/<int:pk>/copy/", views.copy_secret, name="credential_copy"),
]