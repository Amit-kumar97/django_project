import os
import sys
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'fuel_optimizer.settings')
sys.path.insert(0, 'c:\\Users\\amit\\Desktop\\Projects\\django_project\\fuel_optimizer')

django.setup()

from routing.models import FuelStation

count = FuelStation.objects.count()
print(f"Total fuel stations in database: {count}")
print()

if count > 0:
    stations = FuelStation.objects.all()[:10]
    for s in stations:
        print(f"Name: {s.name}")
        print(f"  City: {s.city}, State: {s.state}")
        print(f"  Lat: {s.latitude}, Lon: {s.longitude}")
        print(f"  Price: ${s.price_per_gallon}")
        print()
else:
    print("No fuel stations found in database!")
