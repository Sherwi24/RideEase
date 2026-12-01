
document.addEventListener("DOMContentLoaded", function () {

    // DRIVER ONLINE / OFFLINE STATUS

    const driverStatus = document.getElementById("driverStatus");
    const availabilityText = document.getElementById("availabilityText");

    if (driverStatus && availabilityText) {
        driverStatus.addEventListener("change", function () {
            availabilityText.textContent = this.checked
                ? "You are currently online."
                : "You are currently offline.";

            availabilityText.style.color = this.checked ? "green" : "red";
        });
    }

    // RIDE FARE ESTIMATION

    const bookingForm = document.getElementById("ride-booking-form");

    if (!bookingForm) {
        return;
    }

    const estimateButton = document.getElementById("estimate-fare-button");
    const confirmButton = document.getElementById("confirm-booking-button");
    const messageBox = document.getElementById("fare-estimate-message");
    const resultBox = document.getElementById("fare-estimate-result");

    const pickupInput = bookingForm.querySelector('[name="pickup_location"]');
    const destinationInput = bookingForm.querySelector('[name="destination"]');
    const vehicleInputs = bookingForm.querySelectorAll('[name="vehicle"]');
    const csrfInput = bookingForm.querySelector('[name="csrfmiddlewaretoken"]');

    if (
        !estimateButton || !confirmButton || !messageBox ||
        !resultBox || !pickupInput || !destinationInput || !csrfInput
    ) {
        console.error("RideEase booking form elements are missing.");
        return;
    }

    let estimateIsValid = false;
    let estimatedDetails = "";

    function getSelectedVehicle() {
        const selected = bookingForm.querySelector('[name="vehicle"]:checked');
        return selected ? selected.value : "";
    }

    function getCurrentDetails() {
        return JSON.stringify({
            pickup: pickupInput.value.trim(),
            destination: destinationInput.value.trim(),
            vehicle: getSelectedVehicle()
        });
    }

    function showMessage(message, type) {
        messageBox.textContent = message;
        messageBox.className = type === "error"
            ? "alert alert-danger mt-3"
            : type === "success"
                ? "alert alert-success mt-3"
                : "alert alert-info mt-3";
    }

    function clearEstimate() {
        estimateIsValid = false;
        estimatedDetails = "";
        resultBox.style.display = "none";
        confirmButton.style.display = "none";
        confirmButton.disabled = true;
    }

    pickupInput.addEventListener("input", clearEstimate);
    destinationInput.addEventListener("input", clearEstimate);

    vehicleInputs.forEach(function (vehicle) {
        vehicle.addEventListener("change", clearEstimate);
    });

    // ESTIMATE FARE

    estimateButton.addEventListener("click", async function () {

        const pickup = pickupInput.value.trim();
        const destination = destinationInput.value.trim();
        const vehicle = getSelectedVehicle();

        if (!pickup || !destination || !vehicle) {
            showMessage("Enter pickup, destination and select a vehicle.", "error");
            return;
        }

        if (!bookingForm.reportValidity()) {
            return;
        }

        clearEstimate();

        estimateButton.disabled = true;
        estimateButton.textContent = "Calculating...";

        showMessage("Calculating your fare. Please wait...", "info");

        try {

            const formData = new URLSearchParams();
            formData.append("pickup_location", pickup);
            formData.append("destination", destination);
            formData.append("vehicle", vehicle);

            const response = await fetch(bookingForm.dataset.estimateUrl, {
                method: "POST",
                credentials: "same-origin",
                headers: {
                    "Content-Type": "application/x-www-form-urlencoded",
                    "X-CSRFToken": csrfInput.value,
                    "X-Requested-With": "XMLHttpRequest"
                },
                body: formData.toString()
            });

            const responseText = await response.text();

            let data;

            try {
                data = JSON.parse(responseText);
            } catch (error) {
                if (response.status === 403) {
                    throw new Error("Your session or security token has expired. Refresh the page and log in again.");
                }

                if (response.status === 404) {
                    throw new Error("Fare estimation URL not found. Please check the URL configuration.");
                }

                if (response.redirected) {
                    throw new Error("You were redirected. Please refresh the page and log in again.");
                }

                throw new Error("The server returned an HTML page instead of fare data. Check the Daphne terminal for the error.");
            }

            if (!response.ok || !data.success) {
                throw new Error(data.error || "Unable to calculate fare.");
            }

            document.getElementById("estimated-vehicle").textContent = data.vehicle;
            document.getElementById("estimated-distance").textContent = data.distance + " km";
            document.getElementById("estimated-fare").textContent = "₹" + data.fare;

            resultBox.style.display = "block";

            estimateIsValid = true;
            estimatedDetails = getCurrentDetails();

            confirmButton.style.display = "block";
            confirmButton.disabled = false;

            showMessage("Fare calculated successfully! Confirm your booking.", "success");

        } catch (error) {

            showMessage(error.message, "error");
            console.error("RideEase fare estimation error:", error);

        } finally {

            estimateButton.disabled = false;
            estimateButton.innerHTML = '<i class="bi bi-calculator"></i> Estimate Fare';

        }
    });

    // CONFIRM BOOKING

    bookingForm.addEventListener("submit", function (event) {

        if (!estimateIsValid || estimatedDetails !== getCurrentDetails()) {
            event.preventDefault();
            clearEstimate();
            showMessage("Please calculate your fare again before booking.", "error");
            return;
        }

        confirmButton.disabled = true;
        confirmButton.textContent = "Booking Your Ride...";
    });

});
