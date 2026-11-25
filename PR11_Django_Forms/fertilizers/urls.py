from django.urls import path

from . import views

urlpatterns = [
    path('', views.index, name='home'),
    path('fertilizer/<int:fertilizer_id>/', views.detail, name='detail'),
    path('fertilizer/<slug:slug>/', views.detail, name='detail_slug'),
    path('fertilizer/<slug:slug>/image/', views.fertilizer_image, name='fertilizer_image'),
    path('recommendations/', views.recommendations, name='recommendations'),
    path('recommendations/new/', views.recommendation_create, name='recommendation_create'),
    path('recommendations/<int:pk>/edit/', views.recommendation_edit, name='recommendation_edit'),
    path('recommendations/<int:pk>/cancel/', views.recommendation_cancel, name='recommendation_cancel'),
    path('recommendations/<int:pk>/', views.recommendation_detail, name='recommendation_detail'),
    path('statistics/', views.statistics, name='statistics'),
]
