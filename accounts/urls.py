from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView

from .views import RegistrationView


app_name = "accounts"

urlpatterns = [
    path("register/", RegistrationView.as_view(), name="register"),
    path("login/", TokenObtainPairView.as_view(), name="login"),
]
