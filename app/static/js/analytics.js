
let dailyChart = null;
let topLinksChart = null;
let statusChart = null;

async function loadAnalytics() {
    const errorBox = document.getElementById("analytics-error");

    try {
        errorBox.classList.add("d-none");

        const response = await fetch("/api/analytics/summary");

        if (!response.ok) {
            throw new Error("Unable to load analytics data.");
        }

        const result = await response.json();

        if (!result.success) {
            throw new Error("Analytics API returned an error.");
        }

        const data = result.data;

        document.getElementById("total-links").textContent =
            data.total_links;

        document.getElementById("total-clicks").textContent =
            data.total_clicks;

        document.getElementById("active-links").textContent =
            data.active_links;

        document.getElementById("inactive-links").textContent =
            data.inactive_links;

        renderDailyChart(data.daily_clicks);
        renderTopLinksChart(data.top_links);
        renderStatusChart(data.active_links, data.inactive_links);

        document.getElementById("last-updated").textContent =
            "Last updated: " + new Date().toLocaleString();

    } catch (error) {
        errorBox.textContent = error.message;
        errorBox.classList.remove("d-none");
        console.error(error);
    }
}


function renderDailyChart(dailyData) {
    const ctx = document.getElementById("dailyClicksChart");

    if (dailyChart) {
        dailyChart.destroy();
    }

    dailyChart = new Chart(ctx, {
        type: "line",

        data: {
            labels: dailyData.map(item => item.date),

            datasets: [{
                label: "Clicks",
                data: dailyData.map(item => item.clicks),
                borderColor: "#2563eb",
                backgroundColor: "rgba(37, 99, 235, 0.12)",
                fill: true,
                tension: 0.35,
                pointRadius: 5,
                pointHoverRadius: 7
            }]
        },

        options: {
            responsive: true,
            maintainAspectRatio: false,

            plugins: {
                legend: {
                    display: true
                }
            },

            scales: {
                y: {
                    beginAtZero: true,
                    ticks: {
                        precision: 0
                    }
                }
            }
        }
    });
}


function renderTopLinksChart(topLinks) {
    const ctx = document.getElementById("topLinksChart");

    if (topLinksChart) {
        topLinksChart.destroy();
    }

    topLinksChart = new Chart(ctx, {
        type: "bar",

        data: {
            labels: topLinks.map(item => item.short_code),

            datasets: [{
                label: "Total Clicks",
                data: topLinks.map(item => item.click_count),
                backgroundColor: "#6366f1",
                borderRadius: 6
            }]
        },

        options: {
            indexAxis: "y",
            responsive: true,
            maintainAspectRatio: false,

            plugins: {
                legend: {
                    display: false
                }
            },

            scales: {
                x: {
                    beginAtZero: true,
                    ticks: {
                        precision: 0
                    }
                }
            }
        }
    });
}


function renderStatusChart(active, inactive) {
    const ctx = document.getElementById("linkStatusChart");

    if (statusChart) {
        statusChart.destroy();
    }

    statusChart = new Chart(ctx, {
        type: "doughnut",

        data: {
            labels: ["Active", "Inactive"],

            datasets: [{
                data: [active, inactive],
                backgroundColor: ["#16a34a", "#dc2626"],
                borderWidth: 0
            }]
        },

        options: {
            responsive: true,
            maintainAspectRatio: false,

            plugins: {
                legend: {
                    position: "bottom"
                }
            }
        }
    });
}


document.addEventListener("DOMContentLoaded", loadAnalytics);
