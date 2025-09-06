from flask import Flask, jsonify, request, render_template
from flask_cors import CORS
from geopy.distance import geodesic
import pickle
import numpy as np
import pandas as pd
from datetime import datetime
app = Flask(__name__)
CORS(app)

with open("gps_detection_model.pkl", "rb") as f:
    model = pickle.load(f)

gps_data = pd.read_csv("600datagps.csv")
data_log = []
current_index = 0  
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/gps-data', methods=['GET'])
def get_gps_data():
    global current_index

    if current_index >= len(gps_data):
        return jsonify({"error": "No more data available"}), 404

    current_gps_data = gps_data.iloc[current_index]
    gps_data_point = {
        "lat": current_gps_data["latitude"],
        "lon": current_gps_data["longitude"],
        "speed": current_gps_data["speed"]
    }

    
    current_index += 1
    return jsonify(gps_data_point)


def detect_anomaly_and_jamming(new_point):
    distance = geodesic((new_point["lat"], new_point["lon"]),
                        (gps_data.iloc[current_index]["latitude"], gps_data.iloc[current_index]["longitude"])).meters
    speed_change = new_point["speed"] - gps_data.iloc[current_index]["speed"]
    acceleration = speed_change / (distance + 1e-3)

    spoofing_threshold_distance = 100  
    jamming_threshold_acceleration = 15  

    label = 0  
    if distance > spoofing_threshold_distance:
        label = 1  
    if acceleration > jamming_threshold_acceleration:
        label = 2  

    current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    alert_message = f"Normal activity detected at {current_time} [Lat: {new_point['lat']:.6f}, Lon: {new_point['lon']:.6f}]"
    if label == 1:
        alert_message = f"Alert: GPS spoofing detected at {current_time}! [Lat: {new_point['lat']:.6f}, Lon: {new_point['lon']:.6f}]"
    elif label == 2:
        alert_message = f"Alert: GPS jamming detected at {current_time}! [Lat: {new_point['lat']:.6f}, Lon: {new_point['lon']:.6f}]"

    return {
        "is_anomaly": bool(label == 1 or label == 2),
        "is_jamming": bool(label == 2),
        "alert_message": alert_message,
        "features": [[new_point["lat"], new_point["lon"], new_point["speed"], distance, speed_change, acceleration]]
    }


def make_serializable(obj):
    """Convert numpy types to native Python types."""
    if isinstance(obj, (np.integer, np.floating)):
        return obj.item()
    elif isinstance(obj, np.bool_):
        return bool(obj)
    elif isinstance(obj, np.ndarray):
        return obj.tolist()
    return obj


@app.route('/detect-anomaly', methods=['POST'])
def detect_anomaly():
    global current_index, data_log
    new_point = request.json
    print(f"Received new point: {new_point}")

    detection_result = detect_anomaly_and_jamming(new_point)
    print(f"Detection result: {detection_result}")

    data_log.append({"new_point": new_point, "detection_result": detection_result})
    serializable_result = {k: make_serializable(v) for k, v in detection_result.items()}

    print(f"Serialized detection result sent to frontend: {serializable_result}")

    return jsonify(serializable_result)


if __name__ == "__main__":
    app.run(debug=True)
