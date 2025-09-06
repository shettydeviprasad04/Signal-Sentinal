let map, marker;
function initializeMap() {
    map = L.map('map').setView([13.7259, 80.2266], 8); 
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        maxZoom: 19
    }).addTo(map);
    marker = L.marker([13.7259, 80.2266]).addTo(map).bindPopup('Current Location').openPopup();
}

function updateMap(lat, lon) {
    marker.setLatLng([lat, lon]);
    map.setView([lat, lon]); 
    marker.getPopup().setContent(`Current Location: [${lat.toFixed(6)}, ${lon.toFixed(6)}]`);
    marker.openPopup();
}

initializeMap();
const speedCtx = document.getElementById('speedChart').getContext('2d');
const speedData = {
    labels: [],
    datasets: [{
        label: 'Speed (km/h)',
        data: [],
        borderColor: 'blue',
        tension: 0.1,
        fill: false
    }]
};
const speedChart = new Chart(speedCtx, {
    type: 'line',
    data: speedData,
    options: {
        responsive: true,
        maintainAspectRatio: true,
        scales: {
            x: { title: { display: true, text: 'Time' } },
            y: { title: { display: true, text: 'Speed (km/hr)' } }
        }
    }
});

const pieCtx = document.getElementById('eventChart').getContext('2d');
const eventData = {
    labels: ['Anamoly', 'Normal'],
    datasets: [{
        data: [0, 0],
        backgroundColor: ['red', 'green'],
        borderColor: ['white'],
        borderWidth: 2
    }]
};
const eventChart = new Chart(pieCtx, {
    type: 'pie',
    data: eventData,
    options: {
        responsive: true,
        maintainAspectRatio: true
    }
});

document.getElementById('dashboard-link').onclick = () => showSection('dashboard');
document.getElementById('map-link').onclick = () => showSection('map');
function showSection(section) {
    document.querySelectorAll('.content-section').forEach(el => el.style.display = 'none');
    const activeSection = document.getElementById(`${section}-content`);
    activeSection.style.display = 'block';

    if (section === 'map') {
        setTimeout(() => {
            map.invalidateSize(); 
        }, 100); 
    }
}


showSection('dashboard');

let spoofingCount = 0, jammingCount = 0, normalCount = 0;

async function updateGPSData() {
    const gpsResponse = await fetch('/gps-data');
    const gpsData = await gpsResponse.json();

    const anomalyResponse = await fetch('/detect-anomaly', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(gpsData)
    });
    const anomalyData = await anomalyResponse.json();

    const alertMessages = document.getElementById('alert-messages');
    if (anomalyData.is_anomaly || anomalyData.is_jamming) {
        const alert = document.createElement('p');
        alert.classList.add(anomalyData.is_anomaly ? 'alert' : 'jamming-alert');
        alert.innerText = anomalyData.alert_message;
        alertMessages.appendChild(alert);
    }

    document.getElementById('latitude').innerText = gpsData.lat.toFixed(6);
    document.getElementById('longitude').innerText = gpsData.lon.toFixed(6);
    document.getElementById('speed').innerText = gpsData.speed.toFixed(2);
    updateMap(gpsData.lat, gpsData.lon);

    const now = new Date().toLocaleTimeString();
    speedData.labels.push(now);
    speedData.datasets[0].data.push(gpsData.speed);
    if (speedData.labels.length > 10) {
        speedData.labels.shift();
        speedData.datasets[0].data.shift();
    }
    speedChart.update();

    if (anomalyData.is_anomaly) {
        spoofingCount++;
    } else if (anomalyData.is_jamming) {
        jammingCount++;
    } else {
        normalCount++;
    }

    const total = spoofingCount + jammingCount + normalCount;
    eventData.datasets[0].data = [spoofingCount, normalCount];
    eventChart.update();
}

setInterval(updateGPSData, 2000); 
