from django.contrib import admin
from .models import FuelStation, RouteCache


@admin.register(FuelStation)
class FuelStationAdmin(admin.ModelAdmin):
    list_display = ("name", "city", "state", "price_per_gallon", "latitude", "longitude")
    list_filter = ("state",)
    search_fields = ("name", "city", "state")


@admin.register(RouteCache)
class RouteCacheAdmin(admin.ModelAdmin):
    list_display = ("start", "end", "distance_miles", "created_at")
    search_fields = ("start", "end")
