import os
import subprocess
import time

from dotenv import load_dotenv
from influxdb_client import InfluxDBClient
from pydub import AudioSegment
from pydub.effects import high_pass_filter, low_pass_filter
from pydub.generators import Sine

load_dotenv()

# Optional local configuration
FFMPEG_PATH = os.getenv("FFMPEG_PATH")
TEMP_DIR = os.getenv("TEMP_DIR", "temp")

if FFMPEG_PATH:
    AudioSegment.converter = FFMPEG_PATH

if not os.path.exists(TEMP_DIR):
    os.makedirs(TEMP_DIR)

# InfluxDB configuration
INFLUXDB_URL = os.getenv("INFLUXDB_URL")
INFLUXDB_TOKEN = os.getenv("INFLUXDB_TOKEN")
INFLUXDB_ORG = os.getenv("INFLUXDB_ORG")
INFLUXDB_BUCKET = os.getenv("INFLUXDB_BUCKET")


def initialize_influxdb_client():
    """Initialize and return the InfluxDB client."""
    print("Initializing InfluxDB client...")
    client = InfluxDBClient(
        url=INFLUXDB_URL,
        token=INFLUXDB_TOKEN,
        org=INFLUXDB_ORG,
    )
    print("InfluxDB client initialized successfully.")
    return client


influxdb_client = initialize_influxdb_client()


def fetch_data_from_influxdb(measurement, start="-1h"):
    """Fetch recent sensor data from InfluxDB."""
    query = f'''
        from(bucket: "{INFLUXDB_BUCKET}")
        |> range(start: {start})
        |> filter(fn: (r) => r._measurement == "{measurement}")
    '''

    print(f"Query: {query}")

    tables = influxdb_client.query_api().query(
        org=INFLUXDB_ORG,
        query=query,
    )

    results = []
    for table in tables:
        for record in table.records:
            results.append((record.get_time(), record.get_value()))

    print(f"Results for {measurement}: {results}")
    return results


def play_with_ffplay(audio_segment):
    """Export an audio segment to a temporary WAV file and play it with ffplay."""
    temp_file = os.path.join(TEMP_DIR, "temp.wav")
    audio_segment.export(temp_file, format="wav")

    try:
        subprocess.run(
            ["ffplay", "-nodisp", "-autoexit", temp_file],
            check=True,
        )
    finally:
        if os.path.exists(temp_file):
            os.remove(temp_file)


def data_to_music(
    temp_data,
    soil_data,
    light_data,
    max_temp=40,
    max_soil=1,
    max_light=100,
):
    """Convert temperature, soil moisture and light data into audio feedback."""
    if not temp_data or not soil_data or not light_data:
        print("No data found for one or more measurements.")
        return

    temp_value = temp_data[-1][1]
    soil_value = soil_data[-1][1]
    light_value = light_data[-1][1]

    # Map temperature to pitch frequency
    freq_temp = 200 + (1800 * (temp_value / max_temp))
    tone_pitch = Sine(freq_temp).to_audio_segment(duration=500)

    # Map soil moisture to timbre
    if soil_value / max_soil > 0.5:
        tone_timbre = low_pass_filter(
            tone_pitch,
            cutoff=1000 + (soil_value / max_soil) * 2000,
        )
        timbre_desc = "LowPass"
    else:
        tone_timbre = high_pass_filter(
            tone_pitch,
            cutoff=500 + (soil_value / max_soil) * 1500,
        )
        timbre_desc = "HighPass"

    # Map light intensity to rhythm
    interval = 200 + (800 * (1 - (light_value / max_light)))

    print(
        f"Generating music: Frequency={freq_temp:.2f} Hz, "
        f"Timbre={timbre_desc}, Interval={interval:.0f} ms"
    )

    for _ in range(5):
        play_with_ffplay(tone_timbre)
        time.sleep(interval / 1000)


try:
    print("Starting real-time music playback...")

    while True:
        print("Fetching latest data from InfluxDB...")

        temperature_data = fetch_data_from_influxdb(
            "smart_iot_group12/temperature",
            start="-1h",
        )
        soil_moisture_data = fetch_data_from_influxdb(
            "smart_iot_group12/Soil moisture",
            start="-1h",
        )
        light_data = fetch_data_from_influxdb(
            "smart_iot_group12/Light",
            start="-1h",
        )

        print("Generating real-time music from environmental data...")
        data_to_music(
            temperature_data,
            soil_moisture_data,
            light_data,
        )

        time.sleep(1)

except KeyboardInterrupt:
    print("Real-time music playback stopped.")