
document.addEventListener("DOMContentLoaded", function () {
    const statusBox = document.getElementById("driver-live-status");

    if (!statusBox) {
        return;
    }

    if (statusBox.dataset.driverOnline !== "true") {
        return;
    }

    const connectionStatus = document.getElementById(
        "live-connection-status"
    );

    const protocol = window.location.protocol === "https:" ? "wss://" : "ws://";
    const socketUrl = protocol + window.location.host + "/ws/driver/requests/";

    let socket;

    function connectToRideRequests() {
        socket = new WebSocket(socketUrl);

        socket.onopen = function () {
            if (connectionStatus) {
                connectionStatus.textContent =
                    "● Connected — waiting for live ride requests";
                connectionStatus.className = "text-success fw-bold";
            }
        };

        socket.onmessage = function (event) {
            const data = JSON.parse(event.data);

            if (data.type === "ride_request") {
                alert(
                    "NEW RIDE REQUEST!\n\n" +
                    "Pickup: " + data.pickup + "\n" +
                    "Destination: " + data.destination + "\n" +
                    "Vehicle: " + data.vehicle + "\n" +
                    "Distance: " + data.distance + " km\n" +
                    "Fare: ₹" + data.fare
                );

                window.location.reload();
            }
        };

        socket.onclose = function () {
            if (connectionStatus) {
                connectionStatus.textContent =
                    "Connection lost. Reconnecting...";
                connectionStatus.className = "text-warning";
            }

            setTimeout(function () {
                if (statusBox.dataset.driverOnline === "true") {
                    connectToRideRequests();
                }
            }, 3000);
        };

        socket.onerror = function () {
            if (connectionStatus) {
                connectionStatus.textContent =
                    "Live connection error. Trying to reconnect...";
                connectionStatus.className = "text-danger";
            }
        };
    }

    connectToRideRequests();
});
