
let sensorData = [];
let chart = null;
let loading = false;

const statusElement =
    document.getElementById("connection-status");

function setStatus(message, online) {
    statusElement.textContent = message;
    statusElement.className =
        "status " + (online ? "online" : "offline");
}

if (typeof Chart !== "undefined") {
    Chart.defaults.color = "#94a3b8";

    chart = new Chart(
        document.getElementById("sensor-chart"),
        {
            type: "line",
            data: {
                labels: [],
                datasets: [
                    {
                        label: "Raw ADC",
                        data: [],
                        borderColor: "#38bdf8",
                        borderWidth: 1.5,
                        pointRadius: 0
                    },
                    {
                        label: "SMA",
                        data: [],
                        borderColor: "#f59e0b",
                        borderWidth: 2,
                        pointRadius: 0
                    },
                    {
                        label: "EMA",
                        data: [],
                        borderColor: "#34d399",
                        borderWidth: 2,
                        pointRadius: 0
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                animation: false,
                interaction: {
                    mode: "index",
                    intersect: false
                },
                scales: {
                    x: {
                        grid: { color: "#263244" },
                        ticks: { maxTicksLimit: 8 }
                    },
                    y: {
                        grid: { color: "#263244" },
                        title: {
                            display: true,
                            text: "ADC counts"
                        }
                    }
                }
            }
        }
    );
} else {
    document.getElementById("sensor-chart")
        .parentElement.textContent =
        "Chart library unavailable. Check internet access.";
}

async function updateDashboard() {

    if (loading) return;
    loading = true;

    try {
        const limit =
            document.getElementById("history-limit").value;

        const response = await fetch(
            `/sensor/history?device_id=shelf_001&limit=${limit}`,
            { cache: "no-store" }
        );

        if (!response.ok) {
            throw new Error("API request failed");
        }

        sensorData = await response.json();

        if (!sensorData.length) {
            setStatus("Waiting for data", false);
            return;
        }

        const latest = sensorData[sensorData.length - 1];

        const age =
            (Date.now() - new Date(latest.timestamp)) / 1000;

        setStatus(
            age < 15 ? "Sensor Online" : "Sensor Stale",
            age < 15
        );

        document.getElementById("raw-adc").textContent =
            latest.raw_adc.toLocaleString();

        document.getElementById("sma-adc").textContent =
            latest.sma_adc.toLocaleString(
                undefined,
                { maximumFractionDigits: 2 }
            );

        document.getElementById("ema-adc").textContent =
            latest.ema_adc.toLocaleString(
                undefined,
                { maximumFractionDigits: 2 }
            );

        document.getElementById("last-update").textContent =
            `Last reading: ${latest.timestamp} | ` +
            `Age: ${age.toFixed(1)} seconds`;

        if (chart) {
            chart.data.labels = sensorData.map(
                row => new Date(row.timestamp)
                    .toLocaleTimeString()
            );

            chart.data.datasets[0].data =
                sensorData.map(row => row.raw_adc);

            chart.data.datasets[1].data =
                sensorData.map(row => row.sma_adc);

            chart.data.datasets[2].data =
                sensorData.map(row => row.ema_adc);

            chart.update("none");
        }

        const table =
            document.getElementById("readings-table");

        table.replaceChildren();

        sensorData.slice(-10).reverse().forEach(row => {
            const tr = document.createElement("tr");

            const values = [
                row.id,
                row.device_id,
                row.raw_adc,
                row.sma_adc.toFixed(2),
                row.ema_adc.toFixed(2),
                row.timestamp
            ];

            values.forEach(value => {
                const td = document.createElement("td");
                td.textContent = value;
                tr.appendChild(td);
            });

            table.appendChild(tr);
        });

    } catch (error) {
        setStatus("Server Unavailable", false);
        console.error(error);
    } finally {
        loading = false;
    }
}

document.getElementById("export-button")
    .addEventListener("click", () => {

        if (!sensorData.length) return;

        const fields = [
            "id", "device_id", "raw_adc",
            "sma_adc", "ema_adc", "timestamp"
        ];

        const escapeCSV = value =>
            '"' + String(value).replaceAll('"', '""') + '"';

        const csv = [
            fields.join(","),
            ...sensorData.map(row =>
                fields.map(field =>
                    escapeCSV(row[field])
                ).join(",")
            )
        ].join("\n");

        const blob = new Blob(
            [csv],
            { type: "text/csv;charset=utf-8;" }
        );

        const url = URL.createObjectURL(blob);

        const link = document.createElement("a");
        link.href = url;
        link.download = "sensor_readings.csv";
        link.click();

        setTimeout(() => URL.revokeObjectURL(url), 1000);
    });

document.getElementById("history-limit")
    .addEventListener("change", updateDashboard);

updateDashboard();
setInterval(updateDashboard, 5000);
