from django.urls import path

from . import views

urlpatterns = [
    path('', views.CatalogView.as_view(), name='home'),
    path('fertilizer/<int:fertilizer_id>/', views.FertilizerDetailView.as_view(), name='detail'),
    path('fertilizer/<slug:slug>/', views.FertilizerDetailView.as_view(), name='detail_slug'),
    path('fertilizer/<slug:slug>/image/', views.fertilizer_image, name='fertilizer_image'),
    path('recommendations/', views.RecommendationListView.as_view(), name='recommendations'),
    path('recommendations/new/', views.RecommendationCreateView.as_view(), name='recommendation_create'),
    path('recommendations/<int:pk>/edit/', views.RecommendationUpdateView.as_view(), name='recommendation_edit'),
    path('recommendations/<int:pk>/cancel/', views.recommendation_cancel, name='recommendation_cancel'),
    path('recommendations/<int:pk>/', views.RecommendationDetailView.as_view(), name='recommendation_detail'),
    path('statistics/', views.statistics, name='statistics'),
]
