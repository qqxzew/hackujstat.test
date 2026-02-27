import pandas as pd
import requests
import json
import math
import os
from io import StringIO
import datetime
import time
# Настройки сетки
MIN_LON, MAX_LON = 14.22, 14.71
MIN_LAT, MAX_LAT = 49.94, 50.17
GRID_STEPS_X = 60
GRID_STEPS_Y = 60

# Папка для сохранения результата
SAVE_DIR = r"C:\Users\fandr\Desktop\New folder\Air"

def get_aqi_level(value, component):
    if component in ['PM2_5', 'PM2.5']: 
        limits = [10, 20, 25, 50, 75]
    elif component == 'PM10': 
        limits = [20, 40, 50, 100, 150]
    elif component == 'NO2': 
        limits = [40, 90, 120, 230, 340]
    else: 
        return 1
        
    for i, m in enumerate(limits):
        if value <= m: 
            return i + 1
    return 6

def get_distance_km(lat1, lon1, lat2, lon2):
    # Приближенный перевод градусов в километры для широты Праги
    dx = (lon1 - lon2) * 71.5
    dy = (lat1 - lat2) * 111.3
    return math.sqrt(dx**2 + dy**2)

def generate_live_grid():
    print(f"--- Сбор данных о воздухе: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')} ---")
    
    try:
        # 1. Скачиваем актуальные данные
        csv_res = requests.get("https://opendata.chmi.cz/air_quality/now/data/airquality_1h_avg_CZ.csv")
        df = pd.read_csv(StringIO(csv_res.text))
        df.columns = df.columns.str.strip()
        
        meta = requests.get("https://opendata.chmi.cz/air_quality/now/metadata/metadata.json").json()
        
        latest_time = df['startTime'].max()
        current_data = df[df['startTime'] == latest_time]
        
        stations = []

        for loc in meta['data']['Localities']:
            if loc['BasicInfo']['Region'] in ['Praha', 'Hlavní město Praha']:
                name = loc['Name']
                lat, lon = loc['Localization']['LatAsNumber'], loc['Localization']['LonAsNumber']
                
                worst_index = 1
                data_found = False
                
                for program in loc.get('MeasuringPrograms', []):
                    for measurement in program.get('Measurements', []):
                        reg_id = int(measurement['IdRegistration'])
                        comp = measurement['ComponentCode']
                        
                        station_row = current_data[current_data['idRegistration'] == reg_id]
                        if not station_row.empty:
                            val = float(station_row['value'].values[0])
                            if val >= 0:
                                current_idx = get_aqi_level(val, comp)
                                if current_idx > worst_index:
                                    worst_index = current_idx
                                data_found = True
                
                if data_found:
                    stations.append({'name': name, 'lat': lat, 'lon': lon, 'aqi': worst_index})
                    print(f"Получено: {name:<30} | Индекс: {worst_index}")

        if not stations:
            print("Нет данных со станций.")
            return

        # 2. РАСЧЕТ ТЕПЛОВОЙ КАРТЫ
        print("\nРасчет плавных облаков загрязнения...")
        lon_step = (MAX_LON - MIN_LON) / GRID_STEPS_X
        lat_step = (MAX_LAT - MIN_LAT) / GRID_STEPS_Y

        # --- НАСТРОЙКИ ФИЗИКИ ---
      # --- НАСТРОЙКИ ФИЗИКИ ---
        SIGMA = 1      # УМЕНЬШИЛИ! Теперь облако компактное (600 метров) и не смешивается с соседями
        BASE_AQI = 1.3 # Идеально чистый воздух (для окраин)

        features = []

        for x in range(GRID_STEPS_X):
            for y in range(GRID_STEPS_Y):
                lon1 = MIN_LON + x * lon_step
                lat1 = MIN_LAT + y * lat_step
                lon2 = lon1 + lon_step
                lat2 = lat1 + lat_step
                
                center_lon = lon1 + (lon_step / 2)
                center_lat = lat1 + (lat_step / 2)

                numerator = 0
                denominator = 0
                
                for st in stations:
                    dist_km = get_distance_km(center_lat, center_lon, st['lat'], st['lon'])
                    
                    # Гауссово размытие (плавно падает до нуля с расстоянием)
                    weight = math.exp(-0.5 * (dist_km / SIGMA)**2)
                    
                    numerator += weight * st['aqi']
                    denominator += weight
                
                # Логика смешивания: эпицентры остаются грязными, пустоты становятся чистыми
                if denominator < 0.001:
                    final_aqi = BASE_AQI
                else:
                    raw_aqi = numerator / denominator
                    mix_factor = min(1.0, denominator)
                    final_aqi = (raw_aqi * mix_factor) + (BASE_AQI * (1 - mix_factor))

                cell_aqi = round(final_aqi, 2)

                polygon = [
                    [lon1, lat1], [lon2, lat1], [lon2, lat2], [lon1, lat2], [lon1, lat1]
                ]

                features.append({
                    "type": "Feature",
                    "geometry": {"type": "Polygon", "coordinates": [polygon]},
                    "properties": {"aqi": cell_aqi}
                })

        # 3. Сохранение
        os.makedirs(SAVE_DIR, exist_ok=True)
        output_file = os.path.join(SAVE_DIR, 'prague_air_grid.geojson')
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump({"type": "FeatureCollection", "features": features}, f)

        print(f"Готово! Векторная сетка сохранена: {output_file}")

    except Exception as e:
        print(f"Ошибка при выполнении: {e}")

while True:
    generate_live_grid()
    print("Ожидание 1 час до следующего обновления...\n")
    time.sleep(3600)  
if __name__ == "__main__":
    generate_live_grid()