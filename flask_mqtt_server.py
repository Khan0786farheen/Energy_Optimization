from flask import Flask, jsonify
import paho.mqtt.client as mqtt
import json
import csv
import os
import joblib
import numpy as np
from datetime import datetime

app = Flask(__name__)
model = joblib.load("rf_energy_model.pkl")
latest_data = {}

power_history= []
last_power= None

def normalize_data(data):
    return {
        "voltage": data["voltage"] / 250,
        "current": data["current"] / 10,
        "power": data["power"] / 5000,
        "energy": data["energy"],
        "pf": data["power_factor"]
    }

def save_data(data):
    file_exists = os.path.isfile("energy_data.csv")

    with open("energy_data.csv", "a", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["voltage", "current", "real_power", "predicted_state"]
        )

        if not file_exists:
            writer.writeheader()

        writer.writerow(data)


def on_message(client, userdata, msg):
    global latest_data, power_history, last_power

    raw_data = json.loads(msg.payload.decode())

    voltage = raw_data["voltage"]
    current = raw_data["current"]
    pf = raw_data["power_factor"]

    # Calculate real power
    real_power = voltage * current * pf

    # Time features
    now = datetime.now()
    hour = now.hour
    weekday = now.weekday()

    # Rolling window (last 5 readings)
    power_history.append(real_power)
    if len(power_history) > 5:
        power_history.pop(0)

    rp_mean_5min = np.mean(power_history)
    rp_std_5min = np.std(power_history)

    # Power difference
    if last_power is None:
        power_diff = 0
    else:
        power_diff = real_power - last_power

    last_power = real_power

    # Build feature array in EXACT training order
    features = np.array([[ 
        real_power,
        current,
        voltage,
        pf,
        hour,
        weekday,
        rp_mean_5min,
        rp_std_5min,
        power_diff
    ]])

    prediction = model.predict(features)

    if prediction[0] == 1:
        state = "spike"
    else:
        state = "normal"

    latest_data = {
        "voltage": voltage,
        "current": current,
        "real_power": real_power,
        "predicted_state": state
    }

    save_data(latest_data)

    print("Predicted State:", state)

client = mqtt.Client()
client.on_message = on_message
client.connect("localhost", 1883)
client.subscribe("smartbuilding/energy/pzem01")
client.loop_start()

@app.route("/data")
def get_data():
    return jsonify(latest_data)

if __name__ == "__main__":
    app.run(port=5000)