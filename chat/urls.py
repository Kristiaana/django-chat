from django.urls import path

from . import views

app_name = 'chat'

urlpatterns = [
    path('', views.index, name='index'),
    path('name/', views.set_name, name='set_name'),
    path('rooms/new/', views.create_room, name='create_room'),
    path('room/<slug:slug>/', views.room, name='room'),
]
