from django.contrib import messages
from django.contrib.auth.decorators import permission_required
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.db.models import Count, Exists, OuterRef, Prefetch, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.dateparse import parse_date
from django.views.decorators.http import require_http_methods, require_POST

from .forms import RECOMMENDATION_SORTS, FertilizerImageForm, RecommendationFilterForm, RecommendationForm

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


def index(request):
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
    page_obj = Paginator(items, 3).get_page(request.GET.get('page'))
    for item in page_obj:
        item.flowers_text = ' • '.join(dict.fromkeys(link.flower.name for link in item.active_links))

    return render(request, 'fertilizers/index.html', {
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


def detail(request, fertilizer_id=None, slug=None):
    lookup = {'slug': slug} if slug is not None else {'pk': fertilizer_id}
    item = get_object_or_404(Fertilizer.objects.prefetch_related(active_compatibilities()), **lookup)
    item.flowers_text = ' • '.join(dict.fromkeys(link.flower.name for link in item.active_links))
    return render(request, 'fertilizers/detail.html', {'item': item})


def recommendations(request):
    status_type = FertilizerFlower.Status
    filter_fields = RecommendationFilterForm.base_fields
    form = RecommendationFilterForm(request.GET if filter_fields.keys() & request.GET.keys() else None)
    filters = form.cleaned_data if form.is_valid() else {}
    status = filters.get('status') or status_type.ACTIVE
    sort = filters.get('sort') or 'fertilizer'

    items = FertilizerFlower.objects.all()
    if status != 'all':
        items = items.filter(status=status)
    if filters.get('flower') is not None:
        items = items.filter(flower=filters['flower'])
    if filters.get('fertilizer') is not None:
        items = items.filter(fertilizer=filters['fertilizer'])
    if filters.get('date') is not None:
        items = items.for_date(filters['date'])

    rows = recommendation_rows(items).order_by(RECOMMENDATION_SORTS[sort][0], 'pk')
    page = Paginator(rows, 4).get_page(request.GET.get('page'))
    for row in page:
        row['status_label'] = status_type(row['status']).label
    return render(request, 'fertilizers/recommendations.html', {'form': form, 'page_obj': page})


@require_http_methods(['GET', 'POST'])
def recommendation_create(request):
    return recommendation_form(request)


@require_http_methods(['GET', 'POST'])
def recommendation_edit(request, pk):
    recommendation = get_object_or_404(compatibility_pairs().active(), pk=pk)
    return recommendation_form(request, recommendation)


def recommendation_form(request, recommendation=None):
    is_post = request.method == 'POST'
    form = RecommendationForm(request.POST if is_post else None, instance=recommendation)
    if is_post and form.is_valid():
        try:
            with transaction.atomic():
                if recommendation is None:
                    saved = form.save()
                else:
                    saved = form.save(commit=False)
                    saved.save(update_fields=form.Meta.fields)
        except IntegrityError:
            if not form.has_conflict():
                raise
            form.add_error(None, form.conflict_message)
        else:
            messages.success(request, 'Рекомендация сохранена.')
            return redirect('recommendation_detail', pk=saved.pk)
    return render(request, 'fertilizers/recommendation_form.html', {
        'form': form, 'recommendation': recommendation,
    })


@require_POST
def recommendation_cancel(request, pk):
    recommendation = get_object_or_404(FertilizerFlower, pk=pk)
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


def recommendation_detail(request, pk):
    recommendation = get_object_or_404(compatibility_pairs(), pk=pk)
    return render(request, 'fertilizers/recommendation_detail.html', {
        'recommendation': recommendation,
    })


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
