import pandas as pd
from geopy.distance import geodesic
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
import pickle
from sklearn.metrics import accuracy_score

data = pd.read_csv("gps_data.csv")

data['lat_shift'] = data['latitude'].shift(1)
data['lon_shift'] = data['longitude'].shift(1)
data['speed_shift'] = data['speed'].shift(1)

data['distance'] = data.apply(
    lambda row: geodesic((row['latitude'], row['longitude']), 
                         (row['lat_shift'], row['lon_shift'])).meters 
    if not pd.isnull(row['lat_shift']) else 0, axis=1
)
data['speed_change'] = data['speed'] - data['speed_shift']
data['acceleration'] = data['speed_change'] / (data['distance'] + 1e-3)

data['label'] = 0  

data.loc[(data['distance'] > 1000) | (data['speed'] < 2), 'label'] = 1

data.loc[(data['speed'] > 120) | (data['acceleration'] > 15), 'label'] = 2


data = data.dropna()

X = data[['latitude', 'longitude', 'speed', 'distance', 'speed_change', 'acceleration']]
y = data['label']

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.3, random_state=42)

model = RandomForestClassifier(random_state=42)
model.fit(X_train, y_train)
y_pred = model.predict(X_test)

accuracy = accuracy_score(y_test, y_pred)
print(f"Model Accuracy: {accuracy * 100:.2f}%")

with open("gps_detection_model.pkl", "wb") as f:
    pickle.dump(model, f)


def predict_and_alert(model, input_features):
    prediction = model.predict(input_features)
    for pred in prediction:
        if pred == 0:
            print("Alert: Normal activity detected.")
        elif pred == 1:
            print("Alert: Potential GPS spoofing detected!")
        elif pred == 2:
            print("Alert: Potential GPS jamming detected!")
    return prediction


if __name__ == "__main__":
    with open("gps_detection_model.pkl", "rb") as f:
        model = pickle.load(f)

    test_input = pd.DataFrame([{
        'latitude': 13.7275,
        'longitude': 80.2298,
        'speed': 150.0,
        'distance': 600.0,
        'speed_change': 50.0,
        'acceleration': 12.0
    }])

    predict_and_alert(model, test_input)
