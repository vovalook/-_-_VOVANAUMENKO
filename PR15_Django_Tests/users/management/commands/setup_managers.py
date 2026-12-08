from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction


class Command(BaseCommand):
    help = 'Создаёт группу менеджеров рекомендаций. Можно добавить существующего пользователя.'

    def add_arguments(self, parser):
        parser.add_argument('--username')

    @transaction.atomic
    def handle(self, *args, **options):
        group, _ = Group.objects.get_or_create(name='Менеджеры рекомендаций')
        for action in ('view', 'change', 'cancel'):
            group.permissions.add(Permission.objects.get(
                content_type__app_label='fertilizers', codename=f'{action}_fertilizerflower',
            ))
        if options['username']:
            try:
                user = get_user_model().objects.get(username=options['username'])
            except get_user_model().DoesNotExist as exc:
                raise CommandError('Пользователь не найден.') from exc
            user.groups.add(group)
        self.stdout.write(self.style.SUCCESS('Группа менеджеров настроена.'))
