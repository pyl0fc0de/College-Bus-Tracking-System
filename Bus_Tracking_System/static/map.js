setInterval(() => {
    fetch('/api/bus_location/1')
        .then(response => response.json())
        .then(data => {
            console.log(data.latitude, data.longitude);
            // Update marker on map
        });
}, 5000);
