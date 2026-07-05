import os

import paho.mqtt.client as mqtt
from dotenv import load_dotenv
from influxdb_client import InfluxDBClient, Point
from influxdb_client.client.write_api import SYNCHRONOUS

load_dotenv()

# MQTT Broker Configuration
MQTT_BROKER = os.getenv("MQTT_BROKER")
MQTT_PORT = int(os.getenv("MQTT_PORT", 1883))
MQTT_USERNAME = os.getenv("MQTT_USERNAME")
MQTT_PASSWORD = os.getenv("MQTT_PASSWORD")

MQTT_TOPICS = [
    "smart_iot_group12/temperature",
    "smart_iot_group12/Soil moisture",
    "smart_iot_group12/Light",
]

# InfluxDB Configuration
INFLUXDB_URL = os.getenv("INFLUXDB_URL")
INFLUXDB_TOKEN = os.getenv("INFLUXDB_TOKEN")
INFLUXDB_ORG = os.getenv("INFLUXDB_ORG")
INFLUXDB_BUCKET = os.getenv("INFLUXDB_BUCKET")

# Initialize InfluxDB Client
try:
    print("Initializing InfluxDB client...")
    influxdb_client = InfluxDBClient(
        url=INFLUXDB_URL,
        token=INFLUXDB_TOKEN,
        org=INFLUXDB_ORG,
    )
    write_api = influxdb_client.write_api(write_options=SYNCHRONOUS)
    print("InfluxDB client initialized successfully.")
except Exception as e:
    print(f"Error initializing InfluxDB client: {e}")
    raise


def write_to_influxdb(topic, payload):
    """Write MQTT payload values to InfluxDB."""
    try:
        value = float(payload)
        point = Point(topic).field("value", value)
        write_api.write(bucket=INFLUXDB_BUCKET, org=INFLUXDB_ORG, record=point)
        print(f"Written to InfluxDB -> Topic: {topic}, Value: {value}")
    except ValueError:
        print(f"Could not convert payload to float. Payload: {payload}")
    except Exception as e:
        print(f"Error writing to InfluxDB: {e}")


def on_connect(client, userdata, flags, rc):
    """Subscribe to MQTT topics after successful connection."""
    if rc == 0:
        print("Connected to MQTT Broker!")
        for topic in MQTT_TOPICS:
            client.subscribe(topic)
            print(f"Subscribed to topic: {topic}")
    else:
        print(f"Failed to connect, return code {rc}")


def on_message(client, userdata, msg):
    """Handle incoming MQTT messages."""
    print(f"Topic: {msg.topic}, Message: {msg.payload.decode()}")
    write_to_influxdb(msg.topic, msg.payload.decode())


client = mqtt.Client()
client.on_connect = on_connect
client.on_message = on_message

if MQTT_USERNAME and MQTT_PASSWORD:
    client.username_pw_set(MQTT_USERNAME, MQTT_PASSWORD)

try:
    print(f"Connecting to MQTT broker at {MQTT_BROKER}:{MQTT_PORT}...")
    client.connect(MQTT_BROKER, MQTT_PORT, 60)
    client.loop_forever()
except Exception as e:
    print(f"Error: {e}")