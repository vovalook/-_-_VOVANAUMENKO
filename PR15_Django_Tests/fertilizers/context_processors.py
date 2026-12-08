from .models import Flower


def catalog_context(request):
    match = request.resolver_match
    if match is None or (not request.path.startswith('/accounts/') and match.url_name not in {
        'home', 'detail', 'detail_slug', 'recommendations', 'recommendation_detail', 'statistics',
        'recommendation_create', 'recommendation_edit', 'fertilizer_image',
    }):
        return {}
    return {
        'catalog_name': 'Удобрения для цветов',
        'catalog_flower_count': Flower.objects.count(),
    }
