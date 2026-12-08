from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    name = models.CharField('Имя для отображения', max_length=150)
    REQUIRED_FIELDS = ['email', 'name']

    def __str__(self):
        return self.name or self.username
