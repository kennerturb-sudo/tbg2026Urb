import forecast
from pprint import pprint

# pprint()
data = forecast.get_weather("Tallinn")

for row in data:
    print(f"{row['date']} - {row['temperature']}°C - {row['description']}")
    