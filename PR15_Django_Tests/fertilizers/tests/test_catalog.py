from datetime import date

from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse

from fertilizers.models import Fertilizer, FertilizerFlower, Flower
from fertilizers import orm_queries as q


class CatalogTestData:

    @classmethod
    def setUpTestData(cls):
        cls.rose = Flower.objects.create(name='Роза', color='Красный')
        cls.lily = Flower.objects.create(name='Лилия', color='Белый')
        cls.food = Fertilizer.objects.create(
            name='Флора Рост', type='Комплексное', season='Весна–лето',
            dosage='10 мл на 1 л воды', effect='рост', price=280,
        )
        cls.other = Fertilizer.objects.create(
            name='Лист Сила', type='Азотное', season='Весна',
            dosage='5 мл на 1 л воды', effect='листья', price=190,
        )
        FertilizerFlower.objects.create(fertilizer=cls.food, flower=cls.rose)
        FertilizerFlower.objects.create(fertilizer=cls.other, flower=cls.lily)


class ORMProjectTests(CatalogTestData, TestCase):
    def test_basic_reads_and_filters(self):
        self.assertEqual(q.all_fertilizers().count(), 2)
        self.assertEqual(q.fertilizer_by_id(self.food.pk), self.food)
        self.assertEqual(q.fertilizers_by_type('Азотное').count(), 1)
        self.assertEqual(q.affordable_type('Комплексное', 300).count(), 1)
        self.assertEqual(q.fertilizers_by_flower_color('Белый').count(), 1)
        self.assertEqual(q.fertilizers_excluding_type('Азотное').count(), 1)

    def test_search_and_sorts(self):
        self.assertEqual(q.search_fertilizer_name('Рост').count(), 1)
        self.assertEqual(q.search_catalog('роза').count(), 1)
        self.assertEqual(q.fertilizers_by_name().count(), 2)
        self.assertEqual(q.fertilizers_by_type_and_price().count(), 2)

    def test_relations_and_aggregation(self):
        self.assertEqual(q.compatibility_pairs().count(), 2)
        self.assertEqual(q.flowers_with_fertilizers().count(), 2)
        self.assertEqual(q.catalog_summary()['quantity'], 2)
        self.assertEqual(q.fertilizers_with_flower_count().count(), 2)
        self.assertEqual(q.catalog_page(1, 1).paginator.num_pages, 2)
        self.assertEqual(q.flowers_with_fertilizer_count().count(), 2)
        self.assertEqual(q.fertilizer_types_summary().count(), 2)

    def test_existing_pages_and_invalid_parameters(self):
        client = Client()
        self.assertEqual(client.get('/').status_code, 200)
        self.assertContains(client.get('/?q=роза'), 'Флора Рост')
        self.assertContains(client.get('/?type=Азотное'), 'Лист Сила')
        self.assertEqual(client.get(f'/fertilizer/{self.food.pk}/').status_code, 200)
        self.assertEqual(client.get('/fertilizer/9999/').status_code, 404)
        self.assertEqual(client.get('/?page=abc&sort=does_not_exist').status_code, 200)

    def test_create_update_delete(self):
        obj = Fertilizer.objects.create(
            name='Учебное', type='Минеральное', season='Лето',
            dosage='по инструкции', effect='учебная запись', price=100,
        )
        obj.price = 120
        obj.save()
        self.assertEqual(Fertilizer.objects.get(pk=obj.pk).price, 120)
        obj.delete()
        self.assertFalse(Fertilizer.objects.filter(name='Учебное').exists())


class PR10Tests(CatalogTestData, TestCase):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.active_link = FertilizerFlower.objects.get(fertilizer=cls.food, flower=cls.rose)
        cls.active_link.application_date = date(2026, 11, 15)
        cls.active_link.save(update_fields=['application_date'])
        cls.cancelled_link = FertilizerFlower.objects.create(
            fertilizer=cls.other, flower=cls.rose,
            application_date=date(2026, 11, 15), status=FertilizerFlower.Status.CANCELLED,
        )
        cls.completed_link = FertilizerFlower.objects.create(
            fertilizer=cls.food, flower=cls.lily,
            application_date=date(2026, 11, 15), status=FertilizerFlower.Status.COMPLETED,
        )

    def test_active_catalog_for_flower_and_date(self):
        params = {'flower': self.rose.pk, 'date': '2026-11-15'}
        response = self.client.get('/', params)
        self.assertEqual([item.pk for item in response.context['items']], [self.food.pk])
        for status in [FertilizerFlower.Status.CANCELLED, FertilizerFlower.Status.COMPLETED]:
            self.active_link.status = status
            self.active_link.save(update_fields=['status'])
            response = self.client.get('/', params)
            self.assertEqual(len(response.context['items']), 0)
        response = self.client.get('/', {'flower': self.lily.pk, 'date': '2026-11-16'})
        self.assertEqual([item.pk for item in response.context['items']], [self.other.pk])

    def test_query_set_and_statistics(self):
        links = FertilizerFlower.objects.for_date(date(2026, 11, 15))
        self.assertEqual((links.active().count(), links.cancelled().count(), links.completed().count()), (2, 1, 1))
        response = self.client.get(reverse('statistics'))
        self.assertEqual(response.context['status_summary'], {
            'total': 4, 'active': 2, 'cancelled': 1, 'completed': 1,
        })
        self.assertEqual(response.context['catalog_flower_count'], 2)

    def test_recommendation_filters_sort_and_pagination(self):
        for number in range(3):
            item = Fertilizer.objects.create(
                name=f'Тест {number}', type='Учебное', season='Лето',
                dosage='По инструкции', effect='Описание', price=100,
            )
            FertilizerFlower.objects.create(fertilizer=item, flower=self.rose)
        owner = get_user_model().objects.create_user('gardener')
        self.client.force_login(owner)
        FertilizerFlower.objects.update(author=owner)
        params = {'status': 'all', 'flower': self.rose.pk, 'date': '2026-11-15', 'sort': 'fertilizer'}
        response = self.client.get(reverse('recommendations'), params)
        page = response.context['page_obj']
        self.assertEqual(page.paginator.num_pages, 2)
        self.assertEqual([row['fertilizer_name'] for row in page], ['Лист Сила', 'Тест 0', 'Тест 1', 'Тест 2'])
        self.assertContains(response, 'sort=fertilizer&amp;page=2')
        response = self.client.get(reverse('recommendations'), {**params, 'page': 2})
        self.assertEqual([row['fertilizer_name'] for row in response.context['page_obj']], ['Флора Рост'])
        response = self.client.get(reverse('recommendations'), {**params, 'fertilizer': self.other.pk})
        self.assertEqual([row['pk'] for row in response.context['page_obj']], [self.cancelled_link.pk])
        response = self.client.get(reverse('recommendations'))
        self.assertTrue(all(row['status'] == 'active' for row in response.context['page_obj']))

    def test_generated_field_slug_and_missing_objects(self):
        self.assertTrue(self.food.is_budget)
        self.food.price = 301
        self.food.save(update_fields=['price'])
        self.food.refresh_from_db()
        self.assertFalse(self.food.is_budget)
        self.assertEqual(self.food.slug, 'flora-rost')
        self.assertEqual(self.client.get(self.food.get_absolute_url()).status_code, 200)
        self.assertEqual(self.client.get(reverse('detail_slug', args=['unknown'])).status_code, 404)
        self.client.force_login(get_user_model().objects.create_user('reader'))
        self.assertEqual(self.client.get(reverse('recommendation_detail', args=[9999])).status_code, 404)

    def test_related_data_uses_single_query(self):
        with self.assertNumQueries(1):
            rows = list(q.recommendation_rows(FertilizerFlower.objects.all()))
            self.assertTrue(all(row['fertilizer_name'] and row['flower_name'] for row in rows))
        with self.assertNumQueries(1):
            link = q.compatibility_pairs().get(pk=self.active_link.pk)
            self.assertEqual((link.fertilizer.name, link.flower.name), ('Флора Рост', 'Роза'))

    def test_admin_search_filter_and_inline(self):
        self.client.force_login(get_user_model().objects.create_superuser('admin'))
        response = self.client.get(reverse('admin:fertilizers_fertilizerflower_changelist'), {
            'q': 'Роза', 'status__exact': FertilizerFlower.Status.CANCELLED,
        })
        self.assertEqual(list(response.context['cl'].result_list), [self.cancelled_link])
        response = self.client.get(reverse('admin:fertilizers_fertilizer_change', args=[self.food.pk]))
        self.assertContains(response, 'compatibilities-0-status')
        self.assertContains(response, self.food.slug)
