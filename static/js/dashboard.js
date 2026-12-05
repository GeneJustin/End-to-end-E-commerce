
// ==========================================
// GLOBAL CHARTS
// ==========================================

let revenueChart = null;
let categoryChart = null;
let paymentChart = null;
let deliveryChart = null;


// ==========================================
// HELPERS
// ==========================================

async function api(url, options = {}) {

    const response = await fetch(url, options);

    const result = await response.json();

    if (!response.ok) {
        throw new Error(result.error || "API request failed");
    }

    return result;
}


function formatNumber(value) {

    return new Intl.NumberFormat("id-ID", {
        maximumFractionDigits: 0
    }).format(Number(value || 0));
}


function formatCurrency(value) {

    return "Rp " + formatNumber(value);
}


function fillSelect(id, values, label = null) {

    const select = document.getElementById(id);

    values.forEach(item => {

        const option = document.createElement("option");

        if (typeof item === "object" && item !== null) {
            option.value = item.value;
            option.textContent = item.label;
        } else {
            option.value = item;
            option.textContent = item;
        }

        select.appendChild(option);

    });
}


// ==========================================
// LOAD FILTER OPTIONS
// ==========================================

async function loadFilters() {

    const data = await api("/api/filters");

    fillSelect("year", data.year);

    fillSelect("month", data.month);

    fillSelect("category", data.category);

    fillSelect("payment", data.payment);

    fillSelect("state", data.state);

    fillSelect("delivery", data.delivery);
}


// ==========================================
// GET SELECTED FILTERS
// ==========================================

function getFilters() {

    const ids = [
        "year",
        "month",
        "category",
        "payment",
        "state",
        "delivery"
    ];

    const params = new URLSearchParams();

    ids.forEach(id => {

        params.append(
            id,
            document.getElementById(id).value
        );

    });

    return params.toString();
}


// ==========================================
// KPI
// ==========================================

function updateKPI(data) {

    document.getElementById("revenue").textContent =
        formatCurrency(data.total_revenue);

    document.getElementById("orders").textContent =
        formatNumber(data.total_orders);

    document.getElementById("customers").textContent =
        formatNumber(data.total_customers);

    document.getElementById("late").textContent =
        (data.late_percentage ?? 0) + "%";
}


// ==========================================
// CHART HELPER
// ==========================================

function createChart(canvasId, oldChart, type, labels, values, label) {

    if (oldChart) {
        oldChart.destroy();
    }

    const ctx = document.getElementById(canvasId);

    return new Chart(ctx, {

        type: type,

        data: {
            labels: labels,

            datasets: [{
                label: label,
                data: values,
                borderWidth: 2,
                tension: 0.35,
                backgroundColor: [
                    "#269b8b",
                    "#5276b8",
                    "#e6ad5b",
                    "#a78bca",
                    "#e47c7c",
                    "#7b9dba"
                ],
                borderColor: "#269b8b",
                fill: type === "line"
            }]
        },

        options: {

            responsive: true,
            maintainAspectRatio: false,

            plugins: {
                legend: {
                    display: type !== "line"
                }
            },

            scales: type === "line" || type === "bar" ? {
                y: {
                    beginAtZero: true
                }
            } : {}
        }

    });
}


// ==========================================
// LOAD DASHBOARD
// ==========================================

async function loadDashboard() {

    try {

        const data = await api(
            "/api/dashboard?" + getFilters()
        );

        updateKPI(data.kpi);

        revenueChart = createChart(
            "revenueChart",
            revenueChart,
            "line",
            data.trend.map(x => x.month),
            data.trend.map(x => x.revenue),
            "Revenue"
        );

        categoryChart = createChart(
            "categoryChart",
            categoryChart,
            "bar",
            data.categories.map(x => x.category),
            data.categories.map(x => x.revenue),
            "Revenue"
        );

        paymentChart = createChart(
            "paymentChart",
            paymentChart,
            "doughnut",
            data.payments.map(x => x.payment),
            data.payments.map(x => x.orders),
            "Orders"
        );

        deliveryChart = createChart(
            "deliveryChart",
            deliveryChart,
            "doughnut",
            data.delivery.map(x => x.status),
            data.delivery.map(x => x.total),
            "Orders"
        );

    } catch (error) {

        console.error(error);

        alert("Failed to load dashboard: " + error.message);

    }
}


// ==========================================
// FILTER EVENTS
// ==========================================

document.querySelectorAll(".filter-grid select")
    .forEach(select => {

        select.addEventListener("change", loadDashboard);

    });


document.getElementById("resetFilters")
    .addEventListener("click", () => {

        document.querySelectorAll(".filter-grid select")
            .forEach(select => {
                select.value = "All";
            });

        loadDashboard();

    });


// ==========================================
// PREDICTION DROPDOWNS
// ==========================================

async function loadPredictionOptions() {

    const data = await api("/api/prediction-options");

    const container = document.getElementById(
        "predictionFields"
    );

    container.innerHTML = "";

    Object.entries(data).forEach(([feature, values]) => {

        const group = document.createElement("div");

        group.className = "prediction-field";

        const label = document.createElement("label");

        label.textContent = feature.replaceAll("_", " ");

        const select = document.createElement("select");

        select.dataset.feature = feature;

        values.forEach(value => {

            const option = document.createElement("option");

            option.value = value;
            option.textContent = value;

            select.appendChild(option);

        });

        group.appendChild(label);
        group.appendChild(select);

        container.appendChild(group);

    });

}


// ==========================================
// PREDICT
// ==========================================

async function predictDelivery() {

    try {

        const fields = document.querySelectorAll(
            "#predictionFields select"
        );

        const payload = {};

        fields.forEach(field => {

            payload[field.dataset.feature] =
                field.value;

        });

        const result = await api("/api/predict", {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify(payload)

        });

        const container = document.getElementById(
            "predictionResult"
        );

        const probability = result.probability === null
            ? "Not available"
            : (result.probability * 100).toFixed(2) + "%";

        container.textContent =
            "Prediction: " + result.status +
            " | Probability of late delivery: " + probability;

    } catch (error) {

        alert("Prediction failed: " + error.message);

    }

}


document.getElementById("predictBtn")
    .addEventListener("click", predictDelivery);


// ==========================================
// INITIALIZE
// ==========================================

async function initialize() {

    try {

        await loadFilters();

        await loadPredictionOptions();

        await loadDashboard();

    } catch (error) {

        console.error(error);

        alert("Application initialization failed: " + error.message);

    }

}

initialize();
