
document.addEventListener("DOMContentLoaded", () => {

    // ==================================================
    // DOM ELEMENTS AND GLOBAL VARIABLES
    // ==================================================

    const navigationLinks = document.querySelectorAll(".nav-link");
    const pages = document.querySelectorAll(".page-section");

    const pageHeading = document.getElementById("pageHeading");
    const breadcrumbPage = document.getElementById("breadcrumbPage");

    const menuButton = document.getElementById("menuButton");
    const sidebar = document.getElementById("sidebar");

    let demandChart = null;
    let historicalChart = null;
    let weatherChart = null;
    let monthlyWeatherChart = null;
    let modelComparisonChart = null;
    let crossValidationChart = null;
    let actualPredictedChart = null;    

    let historicalRecords = [];
    let weatherData = null;
    let selectedWeatherVariable = "temp";

    const COLOR_BLACK = "#000000";
    const COLOR_YELLOW = "#ffc400";
    const COLOR_YELLOW_FILL = "rgba(255,196,0,0.25)";
    const COLOR_TICK = "#6b6b6b";
    const COLOR_GRID = "#eeeeee";

    if (window.Chart) {
        Chart.defaults.font.family =
            "'Archivo', system-ui, sans-serif";
    }

    // ==================================================
    // CURRENT DATE
    // ==================================================

    const currentDateElement =
        document.getElementById("currentDate");

    if (currentDateElement) {
        currentDateElement.textContent =
            new Date().toLocaleDateString("en-IN", {
                day: "numeric",
                month: "short",
                year: "numeric"
            });
    }

    
    // ------------------------------------------
    // PAGE NAVIGATION
    // ------------------------------------------

    const pageNames = {
        overview: "Dashboard Overview",
        forecast: "Demand Forecast",
        historical: "Historical Analytics",
        weather: "Weather Analytics",
        risk: "Risk Monitoring",
        advisory: "Energy Advisory",
        model: "Model Insights"
    };

    navigationLinks.forEach(link => {

        link.addEventListener("click", event => {

            event.preventDefault();

            const selectedPage = link.dataset.page;

            const selectedSection =
                document.getElementById(selectedPage);

            if (!selectedSection) {
                console.error("Page not found:", selectedPage);
                return;
            }

            // Update active sidebar menu.
            navigationLinks.forEach(item => {
                item.classList.remove("active");
            });

            link.classList.add("active");

            // Display the selected page.
            pages.forEach(page => {
                page.classList.remove("active");
            });

            selectedSection.classList.add("active");

            // Resize Historical Analytics chart.
            if (selectedPage === "historical" && historicalChart) {
                historicalChart.resize();
            }

            // Resize Overview chart.
            if (selectedPage === "overview" && demandChart) {
                demandChart.resize();
            }

            // Weather Analytics.
            if (selectedPage === "weather") {

                if (weatherChart) {
                    weatherChart.resize();
                }

                if (monthlyWeatherChart) {
                    monthlyWeatherChart.resize();
                }

                if (!weatherData) {
                    loadWeatherAnalytics();
                }
            }

            // Model Insights.
            if (selectedPage === "model") {

                if (modelComparisonChart) {
                    modelComparisonChart.resize();
                }

                if (crossValidationChart) {
                    crossValidationChart.resize();
                }

                if (actualPredictedChart) {
                    actualPredictedChart.resize();
                }
            }

            // Update top heading.
            pageHeading.textContent =
                pageNames[selectedPage];

            breadcrumbPage.textContent =
                pageNames[selectedPage];

            // Close mobile sidebar.
            sidebar.classList.remove("open");

        });

    });

    // ==================================================
    // MOBILE SIDEBAR
    // ==================================================

    if (menuButton && sidebar) {
        menuButton.addEventListener("click", () => {
            sidebar.classList.toggle("open");
        });
    }

    // ==================================================
    // COMMON HELPERS
    // ==================================================

    function formatNumber(value, decimals = 0) {

        const number = Number(value);

        if (!Number.isFinite(number)) {
            return "—";
        }

        return number.toLocaleString("en-IN", {
            minimumFractionDigits: decimals,
            maximumFractionDigits: decimals
        });
    }

    function showMessage(element, message) {

        if (element) {
            element.textContent = message;
        }
    }

    function dateOnly(value) {
        return String(value).slice(0, 10);
    }

    function getValueIgnoreCase(object, possibleNames) {

        if (!object) return undefined;

        const keys = Object.keys(object);

        for (const name of possibleNames) {
            const match = keys.find(
                key => key.toLowerCase() === name.toLowerCase()
            );

            if (match !== undefined) {
                return object[match];
            }
        }

        return undefined;
    }

    // ==================================================
    // API REQUEST HELPER
    // ==================================================

    async function apiRequest(endpoint) {

        const response = await fetch(endpoint);

        let data;

        try {
            data = await response.json();
        } catch {
            throw new Error("The server returned an invalid response.");
        }

        if (!response.ok) {
            throw new Error(
                data.error || `API request failed: ${response.status}`
            );
        }

        return data;
    }

    // ==================================================
    // 1. DASHBOARD SUMMARY
    // ==================================================

    async function loadSummary() {

        try {

            const data = await apiRequest(
                "/api/dashboard/summary"
            );

            const total = document.getElementById("totalRecords");
            const average = document.getElementById("averageDemand");
            const maximum = document.getElementById("maximumDemand");
            const latest = document.getElementById("latestDemand");
            const latestDate = document.getElementById("latestDate");

            if (total) {
                total.textContent = formatNumber(data.total_records);
            }

            if (average) {
                average.textContent =
                    formatNumber(data.average_demand_mw) + " MW";
            }

            if (maximum) {
                maximum.textContent =
                    formatNumber(data.maximum_demand_mw) + " MW";
            }

            if (latest) {
                latest.textContent =
                    formatNumber(data.latest_demand_mw) + " MW";
            }

            if (latestDate) {
                latestDate.textContent =
                    "Recorded: " + data.latest_date;
            }

        } catch (error) {
            console.error("Summary loading error:", error);
        }
    }

    // ==================================================
    // 2. HISTORICAL DEMAND
    // ==================================================

    async function loadDemandHistory() {

        try {

            const data = await apiRequest(
                "/api/dashboard/demand-history"
            );

            if (!Array.isArray(data.records)) {
                throw new Error("Invalid historical data response.");
            }

            historicalRecords = data.records;

            renderDemandChart(historicalRecords);
            renderHistoricalChart(historicalRecords);

        } catch (error) {

            console.error("Demand history error:", error);

            showMessage(
                document.getElementById("demandChartEmpty"),
                "Historical data unavailable. Check the Flask API."
            );
        }
    }

    // ==================================================
    // 3. OVERVIEW DEMAND CHART
    // ==================================================

    function renderDemandChart(records) {

        const canvas = document.getElementById("demandChart");
        const emptyMessage =
            document.getElementById("demandChartEmpty");

        if (!canvas || !window.Chart) return;

        if (!records || records.length === 0) {
            showMessage(emptyMessage, "No historical observations available.");
            return;
        }

        const labels = records.map(item => item.date);
        const values = records.map(item => Number(item.demand_mw));

        if (values.some(value => !Number.isFinite(value))) {
            showMessage(emptyMessage, "Invalid demand values received.");
            return;
        }

        if (emptyMessage) emptyMessage.style.display = "none";

        if (demandChart) demandChart.destroy();

        demandChart = new Chart(canvas, {

            type: "line",

            data: {
                labels,
                datasets: [{
                    label: "Peak Demand (MW)",
                    data: values,
                    borderColor: COLOR_BLACK,
                    backgroundColor: COLOR_YELLOW_FILL,
                    borderWidth: 2,
                    fill: true,
                    tension: 0.3,
                    pointRadius: 0,
                    pointHoverRadius: 4,
                    pointHoverBackgroundColor: COLOR_YELLOW
                }]
            },

            options: {
                responsive: true,
                maintainAspectRatio: false,

                interaction: {
                    intersect: false,
                    mode: "index"
                },

                plugins: {
                    legend: { display: false }
                },

                scales: {
                    x: {
                        ticks: {
                            maxTicksLimit: 8,
                            color: COLOR_TICK
                        },
                        grid: { display: false }
                    },

                    y: {
                        title: {
                            display: true,
                            text: "Demand (MW)"
                        },
                        ticks: { color: COLOR_TICK },
                        grid: { color: COLOR_GRID }
                    }
                }
            }
        });
    }

    // ==================================================
    // 4. HISTORICAL ANALYTICS CHART
    // ==================================================

    function renderHistoricalChart(records) {

        const canvas = document.getElementById("historicalChart");
        const emptyMessage =
            document.getElementById("historicalChartEmpty");

        if (!canvas || !window.Chart) return;

        if (!records || records.length === 0) {
            showMessage(emptyMessage, "No historical records available.");
            return;
        }

        if (emptyMessage) emptyMessage.style.display = "none";

        if (historicalChart) historicalChart.destroy();

        historicalChart = new Chart(canvas, {

            type: "line",

            data: {
                labels: records.map(item => item.date),

                datasets: [{
                    label: "Daily Peak Demand (MW)",
                    data: records.map(item => Number(item.demand_mw)),
                    borderColor: COLOR_BLACK,
                    backgroundColor: COLOR_YELLOW_FILL,
                    fill: true,
                    tension: 0.3,
                    pointRadius: 0,
                    borderWidth: 2
                }]
            },

            options: {
                responsive: true,
                maintainAspectRatio: false,

                plugins: {
                    legend: { position: "bottom" }
                },

                scales: {
                    x: {
                        ticks: {
                            maxTicksLimit: 12,
                            color: COLOR_TICK
                        },
                        grid: { display: false }
                    },

                    y: {
                        title: {
                            display: true,
                            text: "Demand (MW)"
                        },
                        ticks: { color: COLOR_TICK },
                        grid: { color: COLOR_GRID }
                    }
                }
            }
        });
    }

    // ==================================================
    // 5. HISTORICAL DATE FILTER
    // ==================================================

    const applyFilterButton =
        document.getElementById("applyFilter");

    if (applyFilterButton) {

        applyFilterButton.addEventListener("click", () => {

            const start =
                document.getElementById("startDate")?.value;

            const end =
                document.getElementById("endDate")?.value;

            if (!start || !end) {
                alert("Please select both dates.");
                return;
            }

            if (start > end) {
                alert("Start date cannot be after end date.");
                return;
            }

            const filteredRecords = historicalRecords.filter(item => {
                const day = dateOnly(item.date);
                return day >= start && day <= end;
            });

            if (filteredRecords.length === 0) {

                const emptyMessage =
                    document.getElementById("historicalChartEmpty");

                if (emptyMessage) {
                    emptyMessage.style.display = "grid";
                    showMessage(
                        emptyMessage,
                        "No records found for this date range."
                    );
                }

                if (historicalChart) {
                    historicalChart.destroy();
                    historicalChart = null;
                }

                return;
            }

            renderHistoricalChart(filteredRecords);
        });
    }

    // ==================================================
    // 6. FORECAST
    // ==================================================

    async function loadForecast() {

        try {

            const data = await apiRequest(
                "/api/forecast/latest"
            );

            const forecastDemand =
                document.getElementById("forecastDemand");

            const forecastDate =
                document.getElementById("forecastDate");

            const forecastPage =
                document.getElementById("forecastPageContent");

            if (forecastDemand) {
                forecastDemand.innerHTML =
                    `${formatNumber(data.predicted_demand_mw, 2)} <small>MW</small>`;
            }

            if (forecastDate) {
                forecastDate.textContent = data.forecast_date;
            }

            if (forecastPage) {
                forecastPage.textContent =
                    `Predicted peak demand: ${formatNumber(data.predicted_demand_mw, 2)} MW | Forecast date: ${data.forecast_date}`;
            }

        } catch (error) {
            console.error("Forecast loading error:", error);
        }
    }

    // ==================================================
    // 7. RISK AND ENERGY ADVISORY
    // ==================================================

    async function loadRisk() {

        try {

            const data = await apiRequest(
                "/api/risk/latest"
            );

            const riskContent =
                document.getElementById("riskContent");

            const riskPage =
                document.getElementById("riskPageContent");

            const level = String(
                data.risk_level || data.risk_category || ""
            ).toLowerCase();

            let cssClass = "normal";

            if (level.includes("critical")) {
                cssClass = "critical";
            } else if (level.includes("high")) {
                cssClass = "high";
            }

            const badge = document.createElement("span");
            badge.className = `risk-badge ${cssClass}`;
            badge.textContent =
                data.risk_category || data.risk_level || "Unknown";

            const description = document.createElement("p");
            description.className = "risk-detail";

            description.textContent =
                `Predicted demand: ${formatNumber(data.predicted_demand_mw, 2)} MW. High threshold: ${formatNumber(data.high_threshold_mw, 2)} MW. Critical threshold: ${formatNumber(data.critical_threshold_mw, 2)} MW.`;

            if (riskContent) {
                riskContent.replaceChildren(
                    badge.cloneNode(true),
                    description.cloneNode(true)
                );
            }

            if (riskPage) {
                riskPage.replaceChildren(
                    badge.cloneNode(true),
                    description.cloneNode(true)
                );
            }

            const advisoryContent =
                document.getElementById("advisoryContent");

            const advisoryPage =
                document.getElementById("advisoryPageContent");

            if (advisoryContent) {
                advisoryContent.textContent = data.advisory;
            }

            if (advisoryPage) {
                advisoryPage.textContent = data.advisory;
            }

        } catch (error) {
            console.error("Risk loading error:", error);
        }
    }

    // ==================================================
    // 8. WEATHER ANALYTICS - CREATE PAGE CONTENT
    // ==================================================

    function createWeatherLayout() {

        const weatherSection = document.getElementById("weather");

        if (!weatherSection) {
            console.error("Weather page section #weather not found.");
            return;
        }

        // Avoid creating the layout more than once.
        if (document.getElementById("weatherAnalyticsRoot")) {
            return;
        }

        // Remove the old placeholder card, if it exists.
        const oldPlaceholder = Array.from(
            weatherSection.querySelectorAll("*")
        ).find(element =>
            element.children.length === 0 &&
            element.textContent.includes(
                "Weather analysis will be connected"
            )
        );

        if (oldPlaceholder) {
            const oldCard = oldPlaceholder.closest(
                ".card, .chart-card, .panel"
            );

            if (oldCard) {
                oldCard.remove();
            } else {
                oldPlaceholder.remove();
            }
        }

        const root = document.createElement("div");
        root.id = "weatherAnalyticsRoot";

        root.innerHTML = `
            <div style="margin:20px 0;">
                <h2 style="margin-bottom:6px;">Weather Analytics</h2>
                <p style="color:#777;margin-bottom:20px;">
                    Understand the relationship between weather conditions
                    and daily electricity demand.
                </p>

                <div id="weatherStatus"
                     style="padding:14px;margin-bottom:18px;
                     background:#fff;border:1px solid #e5e5e5;
                     border-radius:10px;color:#555;">
                    Loading historical weather data...
                </div>

                <div id="weatherStats"
                     style="display:grid;
                     grid-template-columns:repeat(auto-fit,minmax(160px,1fr));
                     gap:14px;margin-bottom:20px;">

                    <div class="weather-stat">
                        <span>Weather variable</span>
                        <strong id="weatherVariableName">—</strong>
                    </div>

                    <div class="weather-stat">
                        <span>Average value</span>
                        <strong id="weatherMean">—</strong>
                    </div>

                    <div class="weather-stat">
                        <span>Minimum value</span>
                        <strong id="weatherMinimum">—</strong>
                    </div>

                    <div class="weather-stat">
                        <span>Maximum value</span>
                        <strong id="weatherMaximum">—</strong>
                    </div>

                    <div class="weather-stat">
                        <span>Correlation with demand</span>
                        <strong id="weatherCorrelation">—</strong>
                    </div>

                    <div class="weather-stat">
                        <span>Valid records</span>
                        <strong id="weatherRecordCount">—</strong>
                    </div>
                </div>

                <div style="background:#fff;padding:20px;
                    border:1px solid #e5e5e5;border-radius:12px;
                    margin-bottom:20px;">

                    <div style="display:flex;justify-content:space-between;
                        align-items:center;gap:12px;flex-wrap:wrap;">

                        <div>
                            <h3 style="margin:0 0 5px;">
                                Weather vs Electricity Demand
                            </h3>
                            <p style="color:#777;margin:0;">
                                Each point represents one historical day.
                            </p>
                        </div>

                        <select id="weatherVariableSelect"
                            style="padding:10px;border:1px solid #ccc;
                            border-radius:8px;min-width:190px;">
                        </select>
                    </div>

                    <div style="height:350px;margin-top:20px;">
                        <canvas id="weatherScatterChart"></canvas>
                    </div>
                </div>

                <div style="background:#fff;padding:20px;
                    border:1px solid #e5e5e5;border-radius:12px;
                    margin-bottom:20px;">

                    <h3 style="margin-top:0;">
                        Monthly Weather and Demand Trends
                    </h3>

                    <p style="color:#777;">
                        Monthly average weather values and electricity demand.
                    </p>

                    <div style="height:350px;">
                        <canvas id="monthlyWeatherChart"></canvas>
                    </div>
                </div>

                <div style="background:#fff;padding:20px;
                    border:1px solid #e5e5e5;border-radius:12px;
                    margin-bottom:20px;">

                    <h3 style="margin-top:0;">Weather Dataset Information</h3>
                    <div id="weatherDatasetInfo" style="color:#555;">
                        Waiting for data...
                    </div>
                </div>
            </div>

            <style>
                .weather-stat {
                    background:#fff;
                    border:1px solid #e5e5e5;
                    border-left:4px solid #ffc400;
                    border-radius:10px;
                    padding:17px;
                    min-height:85px;
                    display:flex;
                    flex-direction:column;
                    justify-content:center;
                    gap:9px;
                }

                .weather-stat span {
                    color:#777;
                    font-size:13px;
                }

                .weather-stat strong {
                    color:#111;
                    font-size:20px;
                    overflow-wrap:anywhere;
                }
            </style>
        `;

        weatherSection.appendChild(root);
    }

    // ==================================================
    // 9. WEATHER ANALYTICS - LOAD API DATA
    // ==================================================

    async function loadWeatherAnalytics() {

        createWeatherLayout();

        const status = document.getElementById("weatherStatus");

        try {

            const data = await apiRequest(
                "/api/weather/analytics"
            );

            if (!data.weather_variables ||
                Object.keys(data.weather_variables).length === 0) {
                throw new Error("No weather variables were returned by the API.");
            }

            weatherData = data;

            const variableNames =
                Object.keys(data.weather_variables);

            if (!data.weather_variables[selectedWeatherVariable]) {
                selectedWeatherVariable = variableNames[0];
            }

            populateWeatherSelector(variableNames);
            renderWeatherVariable(selectedWeatherVariable);
            renderMonthlyWeatherChart(data.monthly_averages);
            renderWeatherDatasetInfo(data);

            if (status) {
                status.textContent =
                    `Weather analytics loaded successfully: ${formatNumber(data.total_records)} historical records.`;
                status.style.color = "#176b36";
            }

        } catch (error) {

            console.error("Weather analytics error:", error);

            if (status) {
                status.textContent =
                    "Could not load weather analytics: " + error.message;
                status.style.color = "#b00020";
            }
        }
    }

    // ==================================================
    // 10. WEATHER VARIABLE SELECTOR
    // ==================================================

    
    function populateWeatherSelector(variableNames) {

        const selector =
            document.getElementById("weatherVariableSelect");

        if (!selector) return;

        selector.replaceChildren();

        variableNames.forEach(variable => {

            const details = weatherData.weather_variables[variable];

            const option = document.createElement("option");

            option.value = variable;
            option.textContent = details.label || variable;

            selector.appendChild(option);
        });

        selector.value = selectedWeatherVariable;

        selector.onchange = () => {

            selectedWeatherVariable = selector.value;

            // Update weather-demand scatter chart.
            renderWeatherVariable(selectedWeatherVariable);

            // Update monthly demand and weather chart.
            renderMonthlyWeatherChart(weatherData.monthly_averages);
        };
    }


    // ==================================================
    // 11. WEATHER STATISTICS AND SCATTER CHART
    // ==================================================

    function renderWeatherVariable(variable) {

        if (!weatherData) return;

        const details =
            weatherData.weather_variables[variable];

        if (!details) return;

        const records = Array.isArray(details.records)
            ? details.records
            : [];

        const validRecords = records.filter(record =>
            Number.isFinite(Number(record.weather_value)) &&
            Number.isFinite(Number(record.demand_mw))
        );

        const unit = details.unit || "";

        document.getElementById("weatherVariableName").textContent =
            details.label || variable;

        document.getElementById("weatherMean").textContent =
            `${formatNumber(details.mean, 2)} ${unit}`;

        document.getElementById("weatherMinimum").textContent =
            `${formatNumber(details.minimum, 2)} ${unit}`;

        document.getElementById("weatherMaximum").textContent =
            `${formatNumber(details.maximum, 2)} ${unit}`;

        document.getElementById("weatherCorrelation").textContent =
            formatNumber(details.correlation_with_demand, 3);

        document.getElementById("weatherRecordCount").textContent =
            formatNumber(validRecords.length);

        renderWeatherScatterChart(
            validRecords,
            details.label || variable,
            unit
        );
    }

    // ==================================================
    // 12. WEATHER SCATTER CHART
    // ==================================================

    function renderWeatherScatterChart(records, label, unit) {

        const canvas =
            document.getElementById("weatherScatterChart");

        if (!canvas || !window.Chart) return;

        if (weatherChart) {
            weatherChart.destroy();
        }

        weatherChart = new Chart(canvas, {

            type: "scatter",

            data: {
                datasets: [{
                    label: "Daily observations",

                    data: records.map(record => ({
                        x: Number(record.weather_value),
                        y: Number(record.demand_mw),
                        date: record.date
                    })),

                    backgroundColor: "rgba(255,196,0,0.65)",
                    borderColor: COLOR_BLACK,
                    pointRadius: 4,
                    pointHoverRadius: 7
                }]
            },

            options: {
                responsive: true,
                maintainAspectRatio: false,

                plugins: {
                    legend: {
                        display: false
                    },

                    tooltip: {
                        callbacks: {
                            title: items => {
                                const point = items[0]?.raw;
                                return point?.date || "";
                            },

                            label: context => {
                                const point = context.raw;

                                return [
                                    `${label}: ${formatNumber(point.x, 2)} ${unit}`,
                                    `Demand: ${formatNumber(point.y, 2)} MW`
                                ];
                            }
                        }
                    }
                },

                scales: {
                    x: {
                        title: {
                            display: true,
                            text: `${label}${unit ? " (" + unit + ")" : ""}`
                        },
                        grid: { color: COLOR_GRID }
                    },

                    y: {
                        title: {
                            display: true,
                            text: "Electricity Demand (MW)"
                        },
                        grid: { color: COLOR_GRID }
                    }
                }
            }
        });
    }

    // ==================================================
    // 13. MONTHLY WEATHER AND DEMAND CHART
    // ==================================================

    function renderMonthlyWeatherChart(monthlyData) {

        const canvas =
            document.getElementById("monthlyWeatherChart");

        if (!canvas || !window.Chart) return;

        if (monthlyWeatherChart) {
            monthlyWeatherChart.destroy();
        }

        if (!Array.isArray(monthlyData) || monthlyData.length === 0) {
            console.warn("Monthly weather data is unavailable.");
            return;
        }

        const labels = monthlyData.map(item =>
            getValueIgnoreCase(item, ["month_name", "month"]) ?? "Unknown"
        );

        const demandValues = monthlyData.map(item =>
            Number(getValueIgnoreCase(item, [
                "POWER_DEMAND",
                "power_demand",
                "demand_mean_mw",
                "demand"
            ]))
        );

        const variableDetails =
            weatherData.weather_variables[selectedWeatherVariable];

        const weatherValues = monthlyData.map(item =>
            Number(getValueIgnoreCase(item, [
                selectedWeatherVariable
            ]))
        );

        const datasets = [];

        if (demandValues.some(Number.isFinite)) {
            datasets.push({
                type: "bar",
                label: "Average Demand (MW)",
                data: demandValues,
                backgroundColor: "rgba(0,0,0,0.75)",
                borderColor: COLOR_BLACK,
                yAxisID: "y"
            });
        }

        if (weatherValues.some(Number.isFinite)) {
            datasets.push({
                type: "line",
                label: variableDetails.label || selectedWeatherVariable,
                data: weatherValues,
                borderColor: COLOR_YELLOW,
                backgroundColor: COLOR_YELLOW_FILL,
                borderWidth: 3,
                tension: 0.3,
                pointRadius: 4,
                yAxisID: "y1"
            });
        }

        monthlyWeatherChart = new Chart(canvas, {

            type: "bar",
            data: {
                labels,
                datasets
            },

            options: {
                responsive: true,
                maintainAspectRatio: false,

                interaction: {
                    mode: "index",
                    intersect: false
                },

                plugins: {
                    legend: {
                        position: "bottom"
                    }
                },

                scales: {
                    y: {
                        type: "linear",
                        position: "left",
                        title: {
                            display: true,
                            text: "Demand (MW)"
                        },
                        grid: { color: COLOR_GRID }
                    },

                    y1: {
                        type: "linear",
                        position: "right",
                        title: {
                            display: true,
                            text: `${variableDetails.label || selectedWeatherVariable} (${variableDetails.unit || ""})`
                        },
                        grid: {
                            drawOnChartArea: false
                        }
                    },

                    x: {
                        grid: { display: false }
                    }
                }
            }
        });
    }

    // ==================================================
    // 14. WEATHER DATASET INFORMATION
    // ==================================================

    function renderWeatherDatasetInfo(data) {

        const container =
            document.getElementById("weatherDatasetInfo");

        if (!container) return;

        const start = data.date_range?.start || "Unavailable";
        const end = data.date_range?.end || "Unavailable";

        container.innerHTML = "";

        const lines = [
            ["Dataset", data.dataset || "Historical Delhi energy dataset"],
            ["Total records", formatNumber(data.total_records)],
            ["Start date", start],
            ["End date", end],
            ["Average electricity demand",
                `${formatNumber(data.demand_mean_mw, 2)} MW`],
            ["Weather variables", Object.keys(data.weather_variables).length]
        ];

        lines.forEach(([label, value]) => {

            const row = document.createElement("p");
            row.style.margin = "10px 0";

            const strong = document.createElement("strong");
            strong.textContent = `${label}: `;

            row.appendChild(strong);
            row.appendChild(document.createTextNode(String(value)));

            container.appendChild(row);
        });
    }


    // ==================================================
    // MODEL INSIGHTS - LOAD API
    // ==================================================

    async function loadModelInsights() {

        const status = document.getElementById("modelApiStatus");

        try {

            const data = await apiRequest("/api/model/insights");

            if (!data.test_metrics ||
                !Array.isArray(data.model_comparison) ||
                !Array.isArray(data.cross_validation) ||
                !Array.isArray(data.actual_vs_predicted)) {

                throw new Error("Model Insights API returned incomplete data.");
            }

            // ------------------------------------------
            // SELECTED MODEL INFORMATION
            // ------------------------------------------

            const selected = data.selected_model;
            const metrics = data.test_metrics;
            const period = data.test_period;

            document.getElementById("modelName").textContent =
                selected.name;

            document.getElementById("modelAlgorithm").textContent =
                selected.name;

            document.getElementById("modelAlpha").textContent =
                selected.alpha;

            document.getElementById("modelScaling").textContent =
                selected.scaling;

            document.getElementById("modelTarget").textContent =
                selected.target;

            // ------------------------------------------
            // PERFORMANCE METRICS
            // ------------------------------------------

            document.getElementById("modelMae").textContent =
                formatNumber(metrics.mae, 2);

            document.getElementById("modelRmse").textContent =
                formatNumber(metrics.rmse, 2);

            document.getElementById("modelR2").textContent =
                formatNumber(metrics.r2, 3);

            document.getElementById("modelTestRecords").textContent =
                formatNumber(period.records);

            // ------------------------------------------
            // TEST PERIOD
            // ------------------------------------------

            document.getElementById("modelTestStart").textContent =
                period.start_date;

            document.getElementById("modelTestEnd").textContent =
                period.end_date;

            document.getElementById("modelEvaluationNote").textContent =
                data.evaluation_note || "";

            // ------------------------------------------
            // RENDER VISUALIZATIONS
            // ------------------------------------------

            renderModelComparisonChart(data.model_comparison);

            renderModelComparisonTable(data.model_comparison);

            renderCrossValidationChart(data.cross_validation);

            renderActualPredictedChart(data.actual_vs_predicted);

            if (status) {
                status.textContent =
                    `Model evaluation loaded successfully. ` +
                    `${formatNumber(period.records)} test observations available.`;

                status.style.color = "#176b36";
            }

        } catch (error) {

            console.error("Model Insights loading error:", error);

            if (status) {
                status.textContent =
                    "Could not load model evaluation: " + error.message;

                status.style.color = "#b00020";
            }
        }
    }


    // ==================================================
    // MODEL COMPARISON CHART
    // ==================================================

    function renderModelComparisonChart(models) {

        const canvas =
            document.getElementById("modelComparisonChart");

        if (!canvas || !window.Chart) return;

        if (modelComparisonChart) {
            modelComparisonChart.destroy();
        }

        const labels = models.map(item => item.model);

        modelComparisonChart = new Chart(canvas, {

            type: "bar",

            data: {

                labels: labels,

                datasets: [

                    {
                        label: "MAE (MW)",

                        data: models.map(item => item.mae),

                        backgroundColor: "rgba(255,196,0,0.85)",

                        borderColor: "#d6a000",

                        borderWidth: 1
                    },

                    {
                        label: "RMSE (MW)",

                        data: models.map(item => item.rmse),

                        backgroundColor: "rgba(0,0,0,0.75)",

                        borderColor: "#000000",

                        borderWidth: 1
                    }

                ]
            },

            options: {

                responsive: true,

                maintainAspectRatio: false,

                indexAxis: "y",

                interaction: {
                    intersect: false,
                    mode: "index"
                },

                plugins: {

                    legend: {
                        position: "bottom"
                    },

                    tooltip: {
                        callbacks: {
                            label: context =>
                                `${context.dataset.label}: ${formatNumber(context.raw, 2)}`
                        }
                    }
                },

                scales: {

                    x: {
                        beginAtZero: true,

                        title: {
                            display: true,
                            text: "Prediction Error (MW)"
                        },

                        grid: {
                            color: COLOR_GRID
                        }
                    },

                    y: {
                        grid: {
                            display: false
                        }
                    }
                }
            }
        });
    }


    // ==================================================
    // MODEL COMPARISON TABLE
    // ==================================================

    function renderModelComparisonTable(models) {

        const tbody =
            document.getElementById("modelComparisonTableBody");

        if (!tbody) return;

        tbody.replaceChildren();

        models.forEach(model => {

            const row = document.createElement("tr");

            const values = [
                model.model,
                formatNumber(model.mae, 2),
                formatNumber(model.rmse, 2),
                formatNumber(model.r2, 3)
            ];

            values.forEach((value, index) => {

                const cell = document.createElement("td");

                cell.textContent = value;

                cell.style.padding = "13px";

                cell.style.borderBottom = "1px solid #eeeeee";

                if (index === 0) {
                    cell.style.fontWeight = "600";
                }

                row.appendChild(cell);
            });

            // Highlight the selected production model.
            if (
                model.model.toLowerCase() === "ridge regression"
            ) {
                row.style.backgroundColor = "#fff8df";
            }

            tbody.appendChild(row);
        });
    }


    // ==================================================
    // CROSS-VALIDATION CHART
    // ==================================================

    function renderCrossValidationChart(results) {

        const canvas =
            document.getElementById("crossValidationChart");

        if (!canvas || !window.Chart) return;

        if (crossValidationChart) {
            crossValidationChart.destroy();
        }

        const labels = results.map(item =>
            `${item.model} (${item.experiment.includes("Advanced") ? "Advanced" : "Linear"})`
        );

        const values = results.map(item =>
            Number(item.cv_rmse)
        );

        crossValidationChart = new Chart(canvas, {

            type: "bar",

            data: {

                labels: labels,

                datasets: [{

                    label: "Cross-Validation RMSE",

                    data: values,

                    backgroundColor: "rgba(255,196,0,0.8)",

                    borderColor: "#d6a000",

                    borderWidth: 1
                }]
            },

            options: {

                indexAxis: "y",

                responsive: true,

                maintainAspectRatio: false,

                plugins: {

                    legend: {
                        display: false
                    },

                    tooltip: {
                        callbacks: {
                            label: context =>
                                `CV RMSE: ${formatNumber(context.raw, 2)} MW`
                        }
                    }
                },

                scales: {

                    x: {

                        beginAtZero: true,

                        title: {
                            display: true,
                            text: "Cross-Validation RMSE (MW)"
                        },

                        grid: {
                            color: COLOR_GRID
                        }
                    },

                    y: {
                        grid: {
                            display: false
                        }
                    }
                }
            }
        });
    }


    // ==================================================
    // ACTUAL VS PREDICTED CHART
    // ==================================================

    function renderActualPredictedChart(records) {

        const canvas =
            document.getElementById("actualPredictedChart");

        if (!canvas || !window.Chart) return;

        if (actualPredictedChart) {
            actualPredictedChart.destroy();
        }

        const labels = records.map(item => item.date);

        const actualValues = records.map(item =>
            Number(item.actual_demand_mw)
        );

        const ridgeValues = records.map(item =>
            Number(item.ridge_prediction_mw)
        );

        const naiveValues = records.map(item =>
            Number(item.naive_prediction_mw)
        );

        actualPredictedChart = new Chart(canvas, {

            type: "line",

            data: {

                labels: labels,

                datasets: [

                    {
                        label: "Actual Demand",

                        data: actualValues,

                        borderColor: "#000000",

                        backgroundColor: "#000000",

                        borderWidth: 2.5,

                        pointRadius: 0,

                        tension: 0.2
                    },

                    {
                        label: "Ridge Regression",

                        data: ridgeValues,

                        borderColor: "#ffc400",

                        backgroundColor: "#ffc400",

                        borderWidth: 2,

                        pointRadius: 0,

                        tension: 0.2
                    },

                    {
                        label: "Naive Baseline",

                        data: naiveValues,

                        borderColor: "#3498db",

                        backgroundColor: "#3498db",

                        borderWidth: 1.5,

                        pointRadius: 0,

                        borderDash: [5, 4],

                        tension: 0.2
                    }

                ]
            },

            options: {

                responsive: true,

                maintainAspectRatio: false,

                interaction: {
                    intersect: false,
                    mode: "index"
                },

                plugins: {

                    legend: {
                        position: "bottom"
                    },

                    tooltip: {
                        callbacks: {
                            label: context =>
                                `${context.dataset.label}: ${formatNumber(context.raw, 2)} MW`
                        }
                    }
                },

                scales: {

                    x: {

                        ticks: {
                            maxTicksLimit: 12
                        },

                        grid: {
                            display: false
                        },

                        title: {
                            display: true,
                            text: "Test Date"
                        }
                    },

                    y: {

                        title: {
                            display: true,
                            text: "Electricity Demand (MW)"
                        },

                        grid: {
                            color: COLOR_GRID
                        }
                    }
                }
            }
        });
    }




    // ==================================================
    // 15. INITIALIZE DASHBOARD
    // ==================================================

    async function initializeDashboard() {

        createWeatherLayout();

        await Promise.allSettled([
            loadSummary(),
            loadDemandHistory(),
            loadForecast(),
            loadRisk()
        ]);

        // Load weather data when the weather page is first opened.
        // If the weather page is already active, load it immediately.
        const weatherPage =
            document.getElementById("weather");

        if (weatherPage &&
            weatherPage.classList.contains("active")) {
            await loadWeatherAnalytics();
        }

        console.log("SmartEnergy frontend initialized.");
    }

    initializeDashboard();

    async function initializeDashboard() {

    createWeatherLayout();

    await Promise.allSettled([
        loadSummary(),
        loadDemandHistory(),
        loadForecast(),
        loadRisk(),
        loadModelInsights()
    ]);

    const weatherPage =
        document.getElementById("weather");

    if (
        weatherPage &&
        weatherPage.classList.contains("active")
    ) {
        await loadWeatherAnalytics();
    }

    console.log("SmartEnergy frontend initialized.");
}

});
