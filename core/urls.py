from django.urls import path
from . import views

urlpatterns = [
    path('route-log/', views.RouteLogView.as_view(), name='route-log'),
]
