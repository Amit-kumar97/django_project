from django.urls import path

from routing.views import CachedRouteAPIView, RouteAPIView

urlpatterns = [
    path("route/", RouteAPIView.as_view(), name="route-api"),
    path("route/cache/", CachedRouteAPIView.as_view(), name="route-cache-api"),
]
