from django.urls import path
from . import views

urlpatterns = [
    path('invite/', views.create_invitation),
    path('accept/<uuid:token>/', views.accept_invitation),
    path('cancel/<uuid:token>/', views.cancel_invitation),
    path('test-circuit/', views.test_circuit),
]