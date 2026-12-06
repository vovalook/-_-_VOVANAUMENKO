from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.db.models import Count, Exists, OuterRef, Prefetch, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.generic import CreateView, DetailView, ListView, TemplateView, UpdateView
from django.utils.dateparse import parse_date
from django.views.decorators.http import require_http_methods, require_POST

from .forms import RECOMMENDATION_SORTS, FertilizerImageForm, RecommendationFilterForm, RecommendationForm

from .mixins import DataMixin
from .models import Fertilizer, FertilizerFlower, Flower
from .orm_queries import (
    catalog_summary,
    compatibility_pairs,
    fertilizer_types_summary,
    recommendation_rows,
    recommendation_summary,
    search_catalog,
)


SORT_FIELDS = {
    'name': 'name',
    'price': 'price',
    'price_desc': '-price',
    'type': 'type',
}


def selected_id(request, key):
    value = request.GET.get(key, '')
    if value.isascii() and value.isdecimal() and len(value) <= 18:
        return int(value)
    return None


def selected_date(request):
    try:
        return parse_date(request.GET.get('date', ''))
    except ValueError:
        return None


def active_compatibilities(date=None):
    links = FertilizerFlower.objects.active().select_related('flower').order_by('flower__name')
    if date is not None:
        links = links.for_date(date)
    return Prefetch('compatibilities', queryset=links, to_attr='active_links')


class CatalogView(DataMixin, TemplateView):
    template_name = 'fertilizers/index.html'
    title_page = 'Подбор удобрений'
    paginate_by = 3

    def get_context_data(self, **kwargs):
        request = self.request
        query = request.GET.get('q', '').strip()
        selected_type = request.GET.get('type', '').strip()
        selected_sort = request.GET.get('sort', 'name')
        if selected_sort not in SORT_FIELDS:
            selected_sort = 'name'

        types = list(Fertilizer.objects.order_by('type').values_list('type', flat=True).distinct())
        if selected_type not in types:
            selected_type = ''

        flower_id = selected_id(request, 'flower')
        date = selected_date(request)
        items = search_catalog(query)
        if selected_type:
            items = items.filter(type=selected_type)
        if flower_id is not None or date is not None:
            eligible = FertilizerFlower.objects.active().filter(fertilizer_id=OuterRef('pk'))
            if flower_id is not None:
                eligible = eligible.filter(flower_id=flower_id)
            if date is not None:
                eligible = eligible.for_date(date)
            items = items.filter(Exists(eligible))

        items = items.prefetch_related(active_compatibilities(date)).order_by(SORT_FIELDS[selected_sort], 'pk')
        page_obj = Paginator(items, self.paginate_by).get_page(request.GET.get('page'))
        for item in page_obj:
            item.flowers_text = ' • '.join(dict.fromkeys(link.flower.name for link in item.active_links))

        context = super().get_context_data(**kwargs)
        context.update({
            'items': page_obj,
            'page_obj': page_obj,
            'query': query,
            'types': types,
            'selected_type': selected_type,
            'selected_sort': selected_sort,
            'flowers': Flower.objects.all(),
            'selected_flower': flower_id,
            'selected_date': date,
            'summary': catalog_summary(),
        })
        return context


class FertilizerDetailView(DataMixin, DetailView):
    template_name = 'fertilizers/detail.html'
    context_object_name = 'item'
    pk_url_kwarg = 'fertilizer_id'

    def get_queryset(self):
        return Fertilizer.objects.prefetch_related(active_compatibilities())

    def get_title(self):
        return self.object.name

    def get_context_data(self, **kwargs):
        self.object.flowers_text = ' • '.join(dict.fromkeys(
            link.flower.name for link in self.object.active_links
        ))
        return super().get_context_data(**kwargs)


def permitted_recommendations(queryset, user, action='view'):
    if user.has_perm(f'fertilizers.{action}_fertilizerflower'):
        return queryset
    return queryset.filter(author=user)


class RecommendationListView(LoginRequiredMixin, DataMixin, ListView):
    template_name = 'fertilizers/recommendations.html'
    title_page = 'Рекомендации по подкормке'
    allow_empty = True
    ordering = ('fertilizer__name', 'pk')

    def get_queryset(self):
        status_type = FertilizerFlower.Status
        filter_fields = RecommendationFilterForm.base_fields
        params = self.request.GET
        self.filter_form = RecommendationFilterForm(params if filter_fields.keys() & params.keys() else None)
        filters = self.filter_form.cleaned_data if self.filter_form.is_valid() else {}
        status = filters.get('status') or status_type.ACTIVE
        sort = filters.get('sort')
        ordering = (RECOMMENDATION_SORTS[sort][0], 'pk') if sort else self.ordering

        items = permitted_recommendations(FertilizerFlower.objects.all(), self.request.user)
        if status != 'all':
            items = items.filter(status=status)
        if filters.get('flower') is not None:
            items = items.filter(flower=filters['flower'])
        if filters.get('fertilizer') is not None:
            items = items.filter(fertilizer=filters['fertilizer'])
        if filters.get('date') is not None:
            items = items.for_date(filters['date'])

        return recommendation_rows(items).order_by(*ordering)

    def paginate_queryset(self, queryset, page_size):
        paginator = self.get_paginator(queryset, page_size)
        page = paginator.get_page(self.request.GET.get('page'))
        return paginator, page, page.object_list, page.has_other_pages()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        for row in context['page_obj']:
            row['status_label'] = FertilizerFlower.Status(row['status']).label
        context['form'] = self.filter_form
        context['active_count'] = permitted_recommendations(FertilizerFlower.objects.active(), self.request.user).count()
        return context


class RecommendationDetailView(LoginRequiredMixin, DataMixin, DetailView):
    template_name = 'fertilizers/recommendation_detail.html'
    context_object_name = 'recommendation'
    def get_queryset(self):
        return permitted_recommendations(compatibility_pairs().select_related('author'), self.request.user)

    def get_title(self):
        return f'Рекомендация №{self.object.pk} · {self.object.flower.name}'


class RecommendationFormMixin(LoginRequiredMixin, DataMixin):
    form_class = RecommendationForm
    template_name = 'fertilizers/recommendation_form.html'
    context_object_name = 'recommendation'
    http_method_names = ['get', 'post']

    def form_valid(self, form):
        try:
            with transaction.atomic():
                if self.object is None:
                    self.object = form.save()
                else:
                    self.object = form.save(commit=False)
                    self.object.save(update_fields=form.Meta.fields)
        except IntegrityError:
            if not form.has_conflict():
                raise
            form.add_error(None, form.conflict_message)
            return self.form_invalid(form)
        messages.success(self.request, 'Рекомендация сохранена.')
        return redirect('recommendation_detail', pk=self.object.pk)


class RecommendationCreateView(RecommendationFormMixin, CreateView):
    title_page = 'Новая рекомендация'

    def form_valid(self, form):
        form.instance.author = self.request.user
        return super().form_valid(form)


class RecommendationUpdateView(RecommendationFormMixin, UpdateView):
    title_page = 'Редактирование рекомендации'
    def get_queryset(self):
        return permitted_recommendations(compatibility_pairs().active(), self.request.user, 'change')


@login_required
@require_POST
def recommendation_cancel(request, pk):
    recommendation = get_object_or_404(permitted_recommendations(FertilizerFlower.objects.all(), request.user, 'cancel'), pk=pk)
    if recommendation.cancel():
        messages.success(request, 'Рекомендация отменена.')
    return redirect('recommendation_detail', pk=pk)


@permission_required('fertilizers.change_fertilizer', raise_exception=True)
@require_http_methods(['GET', 'POST'])
def fertilizer_image(request, slug):
    item = get_object_or_404(Fertilizer, slug=slug)
    is_post = request.method == 'POST'
    form = FertilizerImageForm(
        request.POST if is_post else None, request.FILES if is_post else None, instance=item,
    )
    if is_post and form.is_valid():
        form.save(commit=False).save(update_fields=['image'])
        messages.success(request, 'Изображение сохранено.')
        return redirect(item)
    return render(request, 'fertilizers/fertilizer_image.html', {'form': form, 'item': item})


def statistics(request):
    status_type = FertilizerFlower.Status
    flowers = Flower.objects.annotate(
        total=Count('fertilizer_links'),
        active=Count('fertilizer_links', filter=Q(fertilizer_links__status=status_type.ACTIVE)),
        cancelled=Count('fertilizer_links', filter=Q(fertilizer_links__status=status_type.CANCELLED)),
        completed=Count('fertilizer_links', filter=Q(fertilizer_links__status=status_type.COMPLETED)),
    )
    return render(request, 'fertilizers/statistics.html', {
        'status_summary': recommendation_summary(),
        'catalog_summary': catalog_summary(),
        'by_type': fertilizer_types_summary(),
        'by_flower': flowers,
    })
