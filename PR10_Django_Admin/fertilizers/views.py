from django.core.paginator import Paginator
from django.db.models import Count, Exists, OuterRef, Prefetch, Q
from django.shortcuts import get_object_or_404, render
from django.utils.dateparse import parse_date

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
RECOMMENDATION_SORT_FIELDS = {
    'fertilizer': 'fertilizer__name',
    'flower': 'flower__name',
    'date': 'application_date',
    'date_desc': '-application_date',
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
        item.flowers_text = ' • '.join(link.flower.name for link in item.active_links)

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
    item.flowers_text = ' • '.join(link.flower.name for link in item.active_links)
    return render(request, 'fertilizers/detail.html', {'item': item})


def recommendations(request):
    status_type = FertilizerFlower.Status
    status = request.GET.get('status', status_type.ACTIVE)
    flower_id = selected_id(request, 'flower')
    fertilizer_id = selected_id(request, 'fertilizer')
    date = selected_date(request)
    sort = request.GET.get('sort', 'fertilizer')
    if sort not in RECOMMENDATION_SORT_FIELDS:
        sort = 'fertilizer'

    items = FertilizerFlower.objects.all()
    if status not in (*status_type.values, 'all'):
        status = status_type.ACTIVE
    status_filters = {
        status_type.ACTIVE: items.active,
        status_type.CANCELLED: items.cancelled,
        status_type.COMPLETED: items.completed,
    }
    if status in status_filters:
        items = status_filters[status]()
    if flower_id is not None:
        items = items.filter(flower_id=flower_id)
    if fertilizer_id is not None:
        items = items.filter(fertilizer_id=fertilizer_id)
    if date is not None:
        items = items.for_date(date)

    rows = recommendation_rows(items).order_by(RECOMMENDATION_SORT_FIELDS[sort], 'pk')
    page = Paginator(rows, 4).get_page(request.GET.get('page'))
    for row in page:
        row['status_label'] = status_type(row['status']).label
    return render(request, 'fertilizers/recommendations.html', {
        'page_obj': page,
        'statuses': status_type.choices,
        'selected_status': status,
        'flowers': Flower.objects.all(),
        'selected_flower': flower_id,
        'fertilizers': Fertilizer.objects.only('name'),
        'selected_fertilizer': fertilizer_id,
        'selected_date': date,
        'selected_sort': sort,
    })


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
