from django.contrib import admin

from .models import Fertilizer, FertilizerFlower, Flower

admin.site.site_header = 'Удобрения для цветов'
admin.site.index_title = 'Управление каталогом'


class RecommendationInline(admin.TabularInline):
    model = FertilizerFlower
    extra = 0


@admin.register(Flower)
class FlowerAdmin(admin.ModelAdmin):
    list_display = ('name', 'color')
    search_fields = ('name', 'color')
    list_filter = ('color',)
    ordering = ('name',)
    list_per_page = 10
    inlines = (RecommendationInline,)


@admin.register(Fertilizer)
class FertilizerAdmin(admin.ModelAdmin):
    list_display = ('name', 'type', 'season', 'price', 'is_budget')
    search_fields = ('name', 'type', 'season')
    list_filter = ('type', 'season', 'is_budget')
    ordering = ('name',)
    list_per_page = 10
    readonly_fields = ('slug', 'is_budget')
    inlines = (RecommendationInline,)


@admin.register(FertilizerFlower)
class FertilizerFlowerAdmin(admin.ModelAdmin):
    list_display = ('fertilizer', 'flower', 'status', 'application_date', 'author')
    search_fields = ('fertilizer__name', 'flower__name')
    list_filter = ('status', 'application_date')
    list_select_related = ('fertilizer', 'flower', 'author')
    ordering = ('fertilizer__name', 'flower__name', 'pk')
    list_per_page = 5
