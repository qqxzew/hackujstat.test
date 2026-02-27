import pandas as pd
import requests
from io import StringIO
import datetime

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

def get_live_data():
    try:
        csv_res = requests.get("https://opendata.chmi.cz/air_quality/now/data/airquality_1h_avg_CZ.csv")
        df = pd.read_csv(StringIO(csv_res.text))
        df.columns = df.columns.str.strip()
        
        meta = requests.get("https://opendata.chmi.cz/air_quality/now/metadata/metadata.json").json()
        
        latest_time = df['startTime'].max()
        current_data = df[df['startTime'] == latest_time]
        
        print(f"\n--- Prague Air Quality Report: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')} ---")
        print(f"{'Station Name':<30} | {'Index':<6} | {'Location'}")
        print("-" * 65)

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
                    print(f"{name:<30} | {worst_index:<6} | {lat:.4f}, {lon:.4f}")

    except Exception as e:
        print(f"Error fetching data: {e}")

if __name__ == "__main__":
    get_live_data()