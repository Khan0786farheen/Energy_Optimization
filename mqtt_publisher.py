import json
import time
import random
import paho.mqtt.client as mqtt
from datetime import datetime

broker = "localhost"
port = 1883
topic = "smartbuilding/energy/pzem01"

client = mqtt.Client()
client.connect(broker, port)

print("Publisher started...")

while True:
    data = {
        "device_id": "pzem01",
        "timestamp": datetime.utcnow().isoformat(),
        "voltage": round(random.uniform(220, 240), 2),
        "current": round(random.uniform(1, 5), 2),
        "power": round(random.uniform(200, 1200), 2),
        "energy": round(random.uniform(0.5, 2.0), 2),
        "frequency": 50,
        "power_factor": round(random.uniform(0.85, 0.99), 2)
    }

    client.publish(topic, json.dumps(data))
    print("Published:", data)

    time.sleep(15)