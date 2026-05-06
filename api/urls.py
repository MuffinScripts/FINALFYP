from django.urls import path
from . import views

urlpatterns = [
    path('measure/', views.measure_body, name='measure'),
]