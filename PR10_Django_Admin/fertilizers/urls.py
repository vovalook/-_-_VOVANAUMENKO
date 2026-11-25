from django.urls import path

from . import views

urlpatterns = [
    path('', views.index, name='home'),
    path('fertilizer/<int:fertilizer_id>/', views.detail, name='detail'),
    path('fertilizer/<slug:slug>/', views.detail, name='detail_slug'),
    path('recommendations/', views.recommendations, name='recommendations'),
    path('recommendations/<int:pk>/', views.recommendation_detail, name='recommendation_detail'),
    path('statistics/', views.statistics, name='statistics'),
]
