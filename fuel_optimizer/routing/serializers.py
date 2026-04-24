from rest_framework import serializers


class RouteRequestSerializer(serializers.Serializer):
    start = serializers.CharField(max_length=255)
    end = serializers.CharField(max_length=255)


class FuelStopSerializer(serializers.Serializer):
    location = serializers.CharField()
    coordinates = serializers.ListField(child=serializers.FloatField(), min_length=2, max_length=2)
    price_per_gallon = serializers.FloatField()
    gallons_filled = serializers.FloatField()
    cost = serializers.FloatField()


class RouteDataSerializer(serializers.Serializer):
    distance_miles = serializers.FloatField()
    geometry = serializers.ListField(child=serializers.ListField(child=serializers.FloatField()))


class RouteResponseSerializer(serializers.Serializer):
    route = RouteDataSerializer()
    fuel_stops = FuelStopSerializer(many=True)
    total_fuel_cost = serializers.FloatField()
