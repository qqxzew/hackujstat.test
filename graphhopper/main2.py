import requests

url = "http://localhost:8989/route"

params = {
    "point": ["50.085936,14.382014", "50.085547,14.382251"],
    "profile": "foot",
    "points_encoded": "false"
}

try:
    r = requests.get(url, params=params)
    data = r.json()
    if "paths" in data:
        dist = data['paths'][0]['distance']
        print(f"Путь найден. Дистанция: {dist} метров.")
    else:
        print("Ответ:", data)
except Exception as e:
    print("Ошибка:", e)
    // Если сервер не запущен, выдаст ошибку соединения. Убедитесь, что GraphHopper работает на localhost:8989.