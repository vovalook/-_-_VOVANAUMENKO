from datetime import timedelta
from io import BytesIO
from tempfile import TemporaryDirectory

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from fertilizers.models import FertilizerFlower
from fertilizers.tests.test_catalog import CatalogTestData


class RecommendationFormTests(CatalogTestData, TestCase):
    def setUp(self):
        self.owner = get_user_model().objects.create_user('owner')
        self.client.force_login(self.owner)
        FertilizerFlower.objects.update(author=self.owner)
        self.today = timezone.localdate()
        self.tomorrow = self.today + timedelta(days=1)
        self.payload = {
            'flower': self.rose.pk,
            'fertilizer': self.food.pk,
            'application_date': self.tomorrow.isoformat(),
            'note': 'После полива',
        }

    def create_recommendation(self):
        response = self.client.post(reverse('recommendation_create'), self.payload)
        recommendation = FertilizerFlower.objects.active().get(application_date=self.tomorrow)
        self.assertRedirects(response, reverse('recommendation_detail', args=[recommendation.pk]))
        return recommendation

    def test_create_and_show_form(self):
        response = self.client.get(reverse('recommendation_create'))
        self.assertFalse(response.context['form'].is_bound)
        recommendation = self.create_recommendation()
        self.assertEqual((recommendation.note, recommendation.flower, recommendation.fertilizer),
                         ('После полива', self.rose, self.food))

    def test_author_is_set_by_server_and_preserved_on_edit(self):
        author = get_user_model().objects.create_user('gardener')
        editor = get_user_model().objects.create_user('editor')
        self.client.force_login(author)
        self.payload['author'] = editor.pk
        item = self.create_recommendation()
        self.assertEqual(item.author, author)
        self.client.force_login(editor)
        result = self.client.post(reverse('recommendation_edit', args=[item.pk]), self.payload)
        self.assertEqual(result.status_code, 404)
        self.client.force_login(author)
        item.refresh_from_db()
        self.assertEqual(item.author, author)
        response = self.client.get(reverse('recommendation_detail', args=[item.pk]))
        self.assertContains(response, f'<title>Рекомендация №{item.pk} · {item.flower.name}</title>')
        self.assertContains(response, 'gardener')

    def test_list_title_and_active_count_with_empty_filter_result(self):
        response = self.client.get(reverse('recommendations'), {'status': 'cancelled'})
        self.assertEqual(response.context['active_count'], 2)
        self.assertContains(response, 'Подходящих рекомендаций нет.')
        self.assertContains(response, '<title>Рекомендации по подкормке</title>')

    def test_invalid_filter_is_rendered_without_saving_data(self):
        response = self.client.get(reverse('recommendations'), {
            'date': 'wrong', 'flower': 999999, 'sort': 'invalid',
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(set(response.context['form'].errors), {'date', 'flower', 'sort'})
        self.assertEqual(response.context['page_obj'].paginator.count, 2)

    def test_past_date_is_a_field_error(self):
        response = self.client.post(reverse('recommendation_create'), {
            **self.payload, 'application_date': (self.today - timedelta(days=1)).isoformat(),
        })
        self.assertFormError(response.context['form'], 'application_date',
                             'Дата применения не может быть в прошлом.')
        self.assertEqual(FertilizerFlower.objects.count(), 2)

    def test_duplicate_is_a_non_field_error(self):
        recommendation = self.create_recommendation()
        response = self.client.post(reverse('recommendation_create'), self.payload)
        self.assertFormError(response.context['form'], None,
                             'Для этого цветка уже запланирована такая подкормка на выбранную дату.')
        self.assertEqual(FertilizerFlower.objects.filter(application_date=self.tomorrow).get(), recommendation)

    def test_edit_same_date_and_refuse_conflict(self):
        recommendation = self.create_recommendation()
        url = reverse('recommendation_edit', args=[recommendation.pk])
        self.assertEqual(self.client.get(url).context['form'].initial['application_date'], self.tomorrow)
        response = self.client.post(url, {**self.payload, 'note': 'Уточнение'})
        self.assertRedirects(response, reverse('recommendation_detail', args=[recommendation.pk]))
        recommendation.refresh_from_db()
        self.assertEqual(recommendation.note, 'Уточнение')

        next_date = self.tomorrow + timedelta(days=1)
        FertilizerFlower.objects.create(flower=self.rose, fertilizer=self.food, application_date=next_date)
        response = self.client.post(url, {**self.payload, 'application_date': next_date.isoformat()})
        self.assertTrue(response.context['form'].non_field_errors())
        recommendation.refresh_from_db()
        self.assertEqual(recommendation.application_date, self.tomorrow)

    def test_cancel_and_reschedule(self):
        recommendation = self.create_recommendation()
        url = reverse('recommendation_cancel', args=[recommendation.pk])
        self.assertEqual(self.client.get(url).status_code, 405)
        self.assertEqual(Client(enforce_csrf_checks=True).post(url).status_code, 403)
        self.assertEqual(FertilizerFlower.objects.get(pk=recommendation.pk).status,
                         FertilizerFlower.Status.ACTIVE)
        self.assertEqual(self.client.post(url).status_code, 302)
        self.assertEqual(self.client.post(url).status_code, 302)
        recommendation.refresh_from_db()
        self.assertEqual(recommendation.status, FertilizerFlower.Status.CANCELLED)
        active_rows = self.client.get(reverse('recommendations')).context['page_obj'].object_list
        self.assertNotIn(recommendation.pk, [row['pk'] for row in active_rows])
        new_recommendation = self.create_recommendation()
        self.assertNotEqual(new_recommendation.pk, recommendation.pk)

    def test_completed_record_does_not_block_a_date(self):
        FertilizerFlower.objects.create(
            flower=self.rose, fertilizer=self.food, application_date=self.tomorrow,
            status=FertilizerFlower.Status.COMPLETED,
        )
        self.create_recommendation()

    def test_missing_recommendation_and_csrf_on_create(self):
        self.assertEqual(self.client.get(reverse('recommendation_edit', args=[999999])).status_code, 404)
        self.assertEqual(self.client.post(reverse('recommendation_cancel', args=[999999])).status_code, 404)
        protected_client = Client(enforce_csrf_checks=True)
        create_url = reverse('recommendation_create')
        self.assertEqual(protected_client.post(create_url, self.payload).status_code, 403)
        protected_client.force_login(self.owner)
        protected_client.get(create_url)
        token = protected_client.cookies['csrftoken'].value
        self.assertEqual(protected_client.post(create_url, {**self.payload, 'csrfmiddlewaretoken': token})
                         .status_code, 302)


class FertilizerImageFormTests(CatalogTestData, TestCase):
    def test_upload_permissions_validation_and_display(self):
        url = reverse('fertilizer_image', args=[self.food.slug])
        self.assertContains(self.client.get(self.food.get_absolute_url()), 'Изображение пока не загружено.')
        self.assertEqual(self.client.get(url).status_code, 403)
        self.client.force_login(get_user_model().objects.create_superuser('admin'))

        with TemporaryDirectory() as media_root, override_settings(MEDIA_ROOT=media_root):
            bad_image = SimpleUploadedFile('invalid.png', b'not an image', content_type='image/png')
            response = self.client.post(url, {'image': bad_image})
            self.assertIn('image', response.context['form'].errors)
            self.food.refresh_from_db()
            self.assertFalse(self.food.image)

            buffer = BytesIO()
            Image.new('RGB', (32, 32), 'green').save(buffer, 'PNG')
            image = SimpleUploadedFile('plant.png', buffer.getvalue(), content_type='image/png')
            self.assertRedirects(self.client.post(url, {'image': image}), self.food.get_absolute_url())
            self.food.refresh_from_db()
            self.assertTrue(self.food.image.storage.exists(self.food.image.name))
            self.assertContains(self.client.get(self.food.get_absolute_url()), self.food.image.url)

            admin_url = reverse('admin:fertilizers_fertilizer_change', args=[self.food.pk])
            self.assertContains(self.client.get(admin_url), 'name="image"')
