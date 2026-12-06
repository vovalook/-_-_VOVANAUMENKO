from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from fertilizers.models import FertilizerFlower

from .models import User


class RecommendationInline(admin.TabularInline):
    model = FertilizerFlower
    fk_name = 'author'
    fields = ('flower', 'fertilizer', 'application_date', 'status')
    readonly_fields = fields
    extra = 0
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(User)
class CatalogUserAdmin(UserAdmin):
    list_display = ('username', 'name', 'email', 'is_staff', 'is_active')
    search_fields = ('username', 'name', 'email')
    fieldsets = UserAdmin.fieldsets + (('Профиль', {'fields': ('name',)}),)
    add_fieldsets = UserAdmin.add_fieldsets + (('Профиль', {'fields': ('name', 'email')}),)
    inlines = (RecommendationInline,)
