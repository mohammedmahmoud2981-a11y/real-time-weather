import sqlite3
import requests
from datetime import datetime
from config import API_KEY 

DB_NAME = "weather.db"

# ============ database ============

def create_connection():
    con = sqlite3.connect(DB_NAME)
    return con


def create_table():
    con = create_connection()
    cur = con.cursor()
    cur.execute('''CREATE TABLE IF NOT EXISTS cities(
        id INTEGER PRIMARY KEY,
        name TEXT,
        country TEXT
    )''')
    cur.execute('''CREATE TABLE IF NOT EXISTS weather_readings(
        id INTEGER PRIMARY KEY,
        temperature REAL,
        humidity REAL,
        city_id INTEGER,
        description TEXT,
        recorded_at TIMESTAMP,
        FOREIGN KEY(city_id) REFERENCES cities(id)
    )''')
    con.commit()
    con.close()


def insert_city(name, country):
    con = create_connection()
    cur = con.cursor()
    cur.execute("SELECT id FROM cities WHERE name = ?", (name,))
    row = cur.fetchone()
    if row:
        city_id = row[0]
    else:
        cur.execute("INSERT INTO cities (name, country) VALUES (?, ?)", (name, country))
        city_id = cur.lastrowid
    con.commit()
    con.close()
    return city_id


def insert_weather_reading(temperature, humidity, city_id, description, recorded_at):
    con = create_connection()
    cur = con.cursor()
    cur.execute('''INSERT INTO weather_readings
        (temperature, humidity, city_id, description, recorded_at)
        VALUES (?, ?, ?, ?, ?)''',
        (temperature, humidity, city_id, description, recorded_at))
    con.commit()
    con.close()


# ============ fetch_data ============

def get_weather(city_name):
    url = "https://api.openweathermap.org/data/2.5/weather"
    params = {"q": city_name, "appid": API_KEY, "units": "metric"}

    try:
        response = requests.get(url, params=params, timeout=5)
    except requests.exceptions.ConnectionError:
        print("مفيش اتصال بالإنترنت")
        return None

    if response.status_code == 404:
        print(f"المدينة '{city_name}' مش موجودة")
        return None
    elif response.status_code == 401:
        print("الـ API key غلط أو لسه مفعّلش")
        return None
    elif response.status_code != 200:
        print(f"حصل خطأ: {response.status_code}")
        return None

    return response.json()


def extract_weather_data(json_data):
    return {
        "temperature": json_data["main"]["temp"],
        "humidity": json_data["main"]["humidity"],
        "description": json_data["weather"][0]["description"],
    }


def fetch_and_store(city_name, country):
    raw_data = get_weather(city_name)
    if raw_data is None:
        return

    weather = extract_weather_data(raw_data)
    city_id = insert_city(city_name, country)
    insert_weather_reading(
        weather["temperature"],
        weather["humidity"],
        city_id,
        weather["description"],
        datetime.now(),
    )
    print(f"Data stored for {city_name}")


# ============ report ============

def print_summary_report():
    con = create_connection()
    cur = con.cursor()
    cur.execute('''
        SELECT cities.name,
               AVG(weather_readings.temperature),
               MAX(weather_readings.temperature),
               COUNT(weather_readings.id)
        FROM weather_readings
        JOIN cities ON weather_readings.city_id = cities.id
        GROUP BY cities.name
    ''')
    results = cur.fetchall()
    con.close()

    print("\n=== Weather Summary ===")
    for name, avg_temp, max_temp, count in results:
        print(f"{name:<10} | Avg Temp: {avg_temp:.1f}°C | Max: {max_temp}°C | Readings: {count}")


# ============ main ============

cities = [
    ("Cairo", "Egypt"),
    ("London", "UK"),
    ("Tokyo", "Japan"),
    ("New York", "USA"),
]


def main():
    create_table()
    for name, country in cities:
        fetch_and_store(name, country)
    print_summary_report()


if __name__ == "__main__":
    main()