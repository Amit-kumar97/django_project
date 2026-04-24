from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from routing.models import RouteCache
from routing.serializers import RouteRequestSerializer, RouteResponseSerializer
from routing.services.fuel_service import FuelServiceError, build_fuel_plan
from routing.services.route_service import RouteServiceError, get_route


class RouteAPIView(APIView):
    def post(self, request):
        serializer = RouteRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        start = serializer.validated_data["start"].strip()
        end = serializer.validated_data["end"].strip()

        if start.lower() == end.lower():
            return Response(
                {"detail": "Start and end locations must be different."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            route_data = get_route(start, end)
            fuel_data = build_fuel_plan(
                total_distance_miles=route_data["distance_miles"],
                geometry=route_data["geometry"],
            )
        except RouteServiceError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)
        except FuelServiceError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        response_payload = {
            "route": {
                "distance_miles": route_data["distance_miles"],
                "geometry": route_data["geometry"],
            },
            "fuel_stops": fuel_data["fuel_stops"],
            "total_fuel_cost": fuel_data["total_fuel_cost"],
        }

        output = RouteResponseSerializer(response_payload)
        return Response(output.data, status=status.HTTP_200_OK)


class CachedRouteAPIView(APIView):
    def get(self, request):
        start = request.query_params.get("start")
        end = request.query_params.get("end")

        if start and end:
            cached = RouteCache.objects.filter(start=start, end=end).first()
            if not cached:
                return Response(
                    {"detail": "No cached route found for this start/end pair."},
                    status=status.HTTP_404_NOT_FOUND,
                )

            return Response(
                {
                    "route": {
                        "distance_miles": cached.distance_miles,
                        "geometry": cached.geometry,
                    },
                    "created_at": cached.created_at,
                },
                status=status.HTTP_200_OK,
            )

        latest = RouteCache.objects.order_by("-created_at")[:20]
        payload = [
            {
                "start": item.start,
                "end": item.end,
                "distance_miles": item.distance_miles,
                "created_at": item.created_at,
            }
            for item in latest
        ]
        return Response(payload, status=status.HTTP_200_OK)
