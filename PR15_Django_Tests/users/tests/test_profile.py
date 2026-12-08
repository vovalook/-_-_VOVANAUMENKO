from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core import mail
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from fertilizers.models import FertilizerFlower
from fertilizers.tests.test_catalog import CatalogTestData


class AccountsTests(CatalogTestData, TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user('anna', email='a@example.invalid')
        self.other = get_user_model().objects.create_user('boris')
        self.item = FertilizerFlower.objects.first()
        self.item.author = self.user
        self.item.save(update_fields=['author'])

    def test_guest_and_foreign_access(self):
        for name in ('home', 'statistics', 'detail_slug'):
            args = [self.food.slug] if name == 'detail_slug' else []
            self.assertEqual(self.client.get(reverse(name, args=args)).status_code, 200)
        for name in ('recommendations', 'recommendation_create', 'profile'):
            url = reverse(name)
            self.assertRedirects(self.client.get(url), reverse('login') + '?next=' + url)
        self.client.force_login(self.other)
        for name in ('recommendation_detail', 'recommendation_edit', 'recommendation_cancel'):
            url = reverse(name, args=[self.item.pk])
            response = self.client.post(url) if name == 'recommendation_cancel' else self.client.get(url)
            self.assertEqual(response.status_code, 404)
        self.assertEqual(self.client.get(reverse('recommendations'), {'status': 'all'}).context['page_obj'].paginator.count, 0)
        self.item.refresh_from_db()
        self.assertEqual(self.item.status, FertilizerFlower.Status.ACTIVE)

    def test_permissions_are_independent_and_revocable(self):
        call_command('setup_managers', username=self.other.username, verbosity=0)
        self.client.force_login(self.other)
        edit = reverse('recommendation_edit', args=[self.item.pk])
        self.assertEqual(self.client.get(edit).status_code, 200)
        self.assertTrue(self.client.get(reverse('home')).context['is_manager'])
        self.other.groups.clear()
        self.assertEqual(self.client.get(edit).status_code, 404)
        perm = Permission.objects.get(codename='cancel_fertilizerflower')
        self.other.user_permissions.add(perm)
        self.other.user_permissions.remove(perm)
        cancel = reverse('recommendation_cancel', args=[self.item.pk])
        self.assertEqual(self.client.post(cancel).status_code, 404)
        call_command('setup_managers', username=self.other.username, verbosity=0)
        self.assertEqual(self.client.post(cancel).status_code, 302)
        self.item.refresh_from_db()
        self.assertEqual(self.item.status, FertilizerFlower.Status.CANCELLED)

    def test_registration_profile_login_logout(self):
        password = 'Example-phrase-for-tests-75'
        data = dict(username='iris', name='Ирина', email='i@example.invalid',
                    password1=password, password2=password)
        self.assertRedirects(self.client.post(reverse('register'), data), reverse('register_done'))
        self.assertIn('email', self.client.post(reverse('register'), {**data, 'username': 'other'}).context['form'].errors)
        self.assertRedirects(self.client.post(reverse('login'), {'username': 'iris', 'password': password}), reverse('recommendations'))
        self.client.post(reverse('profile'), {'name': 'Ира', 'email': 'new@example.invalid', 'username': 'other'})
        user = get_user_model().objects.get(username='iris')
        self.assertEqual((user.name, user.email), ('Ира', 'new@example.invalid'))
        self.assertEqual(self.client.get(reverse('logout')).status_code, 405)
        self.assertRedirects(self.client.post(reverse('logout')), reverse('home'))

    def test_password_change_and_reset(self):
        self.user.set_password('Original-phrase-73')
        self.user.save()
        self.client.force_login(self.user)
        self.assertRedirects(self.client.post(reverse('password_change'), {
            'old_password': 'Original-phrase-73', 'new_password1': 'Changed-phrase-87',
            'new_password2': 'Changed-phrase-87',
        }), reverse('password_change_done'))
        self.client.logout()
        for address in ['nobody@example.invalid', self.user.email]:
            self.assertRedirects(self.client.post(reverse('password_reset'), {'email': address}), reverse('password_reset_done'))
        self.assertEqual(len(mail.outbox), 1)
        url = next(line for line in mail.outbox[0].body.splitlines() if line.startswith('http')).split('testserver')[1]
        confirm = self.client.get(url).url
        self.assertRedirects(self.client.post(confirm, {'new_password1': 'Restored-phrase-92',
                            'new_password2': 'Restored-phrase-92'}), reverse('password_reset_complete'))
        self.assertFalse(self.client.get(url).context['validlink'])
        self.assertTrue(self.client.login(username=self.user.username, password='Restored-phrase-92'))
