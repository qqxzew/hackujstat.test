import pandas as pd
import requests
import json
from io import StringIO

def get_aqi_level(value, component):
    if component in ['PM2_5', 'PM2.5']: limits = [10, 20, 25, 50, 75]
    elif component == 'PM10': limits = [20, 40, 50, 100, 150]
    elif component == 'NO2': limits = [40, 90, 120, 230, 340]
    else: return 1
    for i, m in enumerate(limits):
        if value <= m: return i + 1
    return 6

def run():
    # 1. Fetch live data
    csv_res = requests.get("https://opendata.chmi.cz/air_quality/now/data/airquality_1h_avg_CZ.csv")
    df = pd.read_csv(StringIO(csv_res.text))
    df.columns = df.columns.str.strip()
    
    # 2. Fetch metadata
    meta = requests.get("https://opendata.chmi.cz/air_quality/now/metadata/metadata.json").json()
    
    latest_time = df['startTime'].max()
    current_data = df[df['startTime'] == latest_time]

    features = []

    for loc in meta['data']['Localities']:
        if loc['BasicInfo']['Region'] in ['Praha', 'Hlavní město Praha']:
            name = loc['Name']
            lat, lon = loc['Localization']['LatAsNumber'], loc['Localization']['LonAsNumber']
            
            worst_index = 1
            data_found = False
            
            for program in loc.get('MeasuringPrograms', []):
                for measurement in program.get('Measurements', []):
                    reg_id = int(measurement['IdRegistration'])
                    station_row = current_data[current_data['idRegistration'] == reg_id]
                    
                    if not station_row.empty:
                        val = float(station_row['value'].values[0])
                        if val >= 0:
                            current_idx = get_aqi_level(val, measurement['ComponentCode'])
                            if current_idx > worst_index:
                                worst_index = current_idx
                            data_found = True
            
            if data_found:
                # Print to console
                print(f"{name}: Index {worst_index}")
                
                # Add Point to GeoJSON features
                features.append({
                    "type": "Feature",
                    "geometry": {
                        "type": "Point",
                        "coordinates": [lon, lat]
                    },
                    "properties": {
                        "name": name,
                        "index": worst_index
                    }
                })

    # 3. Save as GeoJSON
    geojson_out = {
        "type": "FeatureCollection",
        "features": features
    }

    with open('vzduch_praha.geojson', 'w', encoding='utf-8') as f:
        json.dump(geojson_out, f, ensure_ascii=False)
    
    print(f"\nDone. Saved {len(features)} station points to vzduch_praha.geojson")

if __name__ == "__main__":
    run()