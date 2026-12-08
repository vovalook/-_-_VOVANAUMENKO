from django.contrib.auth import views as auth
from django.urls import path
from django.views.generic import TemplateView

from .forms import LoginForm
from .views import ProfileView, RegisterView

urlpatterns = [
    path('register/', RegisterView.as_view(), name='register'),
    path('register/done/', TemplateView.as_view(template_name='registration/register_done.html'), name='register_done'),
    path('profile/', ProfileView.as_view(), name='profile'),
    path('login/', auth.LoginView.as_view(authentication_form=LoginForm), name='login'),
    path('password_reset/', auth.PasswordResetView.as_view(
        email_template_name='registration/reset_email.txt',
        subject_template_name='registration/reset_subject.txt',
    ), name='password_reset'),
    path('logout/', auth.LogoutView.as_view(), name='logout'),
    path('password_change/', auth.PasswordChangeView.as_view(), name='password_change'),
    path('password_change/done/', auth.PasswordChangeDoneView.as_view(), name='password_change_done'),
    path('password_reset/done/', auth.PasswordResetDoneView.as_view(), name='password_reset_done'),
    path('reset/<uidb64>/<token>/', auth.PasswordResetConfirmView.as_view(), name='password_reset_confirm'),
    path('reset/done/', auth.PasswordResetCompleteView.as_view(), name='password_reset_complete'),
]
