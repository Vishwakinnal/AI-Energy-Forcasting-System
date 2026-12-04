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
    let historicalMonthlyChart = null;
    let historicalWeekdayChart = null;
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

            // Resize all Historical Analytics charts after the page becomes visible.
            if (selectedPage === "historical") {
                [
                    historicalChart,
                    historicalMonthlyChart,
                    historicalWeekdayChart
                ].forEach(chart => {
                    if (chart) chart.resize();
                });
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
            if (pageHeading) {
                pageHeading.textContent = pageNames[selectedPage];
            }

            if (breadcrumbPage) {
                breadcrumbPage.textContent = pageNames[selectedPage];
            }

            // Close mobile sidebar when present.
            if (sidebar) {
                sidebar.classList.remove("open");
            }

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
    // 4. HISTORICAL ANALYTICS - SUMMARY AND THREE CHARTS
    // ==================================================

    function renderHistoricalChart(records) {

        const dailyCanvas = document.getElementById("historicalChart");
        const monthlyCanvas = document.getElementById("historicalMonthlyChart");
        const weekdayCanvas = document.getElementById("historicalWeekdayChart");
        const emptyMessage = document.getElementById("historicalChartEmpty");
        const filterStatus = document.getElementById("historicalFilterStatus");

        // Destroy existing chart instances before redrawing.
        [historicalChart, historicalMonthlyChart, historicalWeekdayChart]
            .forEach(chart => {
                if (chart) chart.destroy();
            });

        historicalChart = null;
        historicalMonthlyChart = null;
        historicalWeekdayChart = null;

        if (!window.Chart) {
            console.error("Chart.js is not loaded.");
            showMessage(emptyMessage, "Charts are unavailable because Chart.js did not load.");
            if (emptyMessage) emptyMessage.style.display = "grid";
            return;
        }

        // Validate and sort observations. Do not fabricate missing dates.
        const validRecords = (Array.isArray(records) ? records : [])
            .map(item => ({
                date: dateOnly(item.date),
                demand: Number(item.demand_mw)
            }))
            .filter(item =>
                /^\d{4}-\d{2}-\d{2}$/.test(item.date) &&
                Number.isFinite(item.demand)
            )
            .sort((a, b) => a.date.localeCompare(b.date));

        // Handle an empty date-filter result.
        if (validRecords.length === 0) {
            if (emptyMessage) {
                emptyMessage.style.display = "grid";
                showMessage(
                    emptyMessage,
                    "No historical records available for the selected date range."
                );
            }

            [
                "historicalRecordCount",
                "historicalMeanDemand",
                "historicalMaxDemand",
                "historicalMinDemand",
                "historicalDateRange"
            ].forEach(id => {
                const element = document.getElementById(id);
                if (element) element.textContent = "—";
            });

            if (filterStatus) {
                filterStatus.textContent = "No observations found for the selected date range.";
            }
            return;
        }

        if (emptyMessage) emptyMessage.style.display = "none";

        const dates = validRecords.map(item => item.date);
        const demands = validRecords.map(item => item.demand);
        const totalDemand = demands.reduce((sum, value) => sum + value, 0);
        const averageDemand = totalDemand / demands.length;
        const maximumDemand = Math.max(...demands);
        const minimumDemand = Math.min(...demands);

        // --------------------------------------------------
        // HISTORICAL KPI CARDS
        // --------------------------------------------------

        const kpiValues = {
            historicalRecordCount: formatNumber(validRecords.length),
            historicalMeanDemand: formatNumber(averageDemand, 2),
            historicalMaxDemand: formatNumber(maximumDemand, 2),
            historicalMinDemand: formatNumber(minimumDemand, 2),
            historicalDateRange: `${dates[0]} to ${dates[dates.length - 1]}`
        };

        Object.entries(kpiValues).forEach(([id, value]) => {
            const element = document.getElementById(id);
            if (element) element.textContent = value;
        });

        if (filterStatus) {
            filterStatus.textContent =
                `Showing ${formatNumber(validRecords.length)} observations from ${dates[0]} to ${dates[dates.length - 1]}.`;
        }

        // --------------------------------------------------
        // DAILY DEMAND TREND
        // --------------------------------------------------

        if (dailyCanvas) {
            historicalChart = new Chart(dailyCanvas, {
                type: "line",
                data: {
                    labels: dates,
                    datasets: [{
                        label: "Daily Peak Demand (MW)",
                        data: demands,
                        borderColor: COLOR_BLACK,
                        backgroundColor: COLOR_YELLOW_FILL,
                        borderWidth: 2,
                        fill: true,
                        tension: 0.25,
                        pointRadius: 0,
                        pointHoverRadius: 4
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    interaction: { intersect: false, mode: "index" },
                    plugins: {
                        legend: { position: "bottom" },
                        tooltip: {
                            callbacks: {
                                label: context =>
                                    `Demand: ${formatNumber(context.raw, 2)} MW`
                            }
                        }
                    },
                    scales: {
                        x: {
                            ticks: { maxTicksLimit: 12, color: COLOR_TICK },
                            grid: { display: false },
                            title: { display: true, text: "Date" }
                        },
                        y: {
                            title: { display: true, text: "Electricity Demand (MW)" },
                            ticks: { color: COLOR_TICK },
                            grid: { color: COLOR_GRID }
                        }
                    }
                }
            });
        }

        // --------------------------------------------------
        // MONTHLY AVERAGE DEMAND
        // Average all selected observations for each calendar month.
        // --------------------------------------------------

        const monthLabels = [
            "Jan", "Feb", "Mar", "Apr", "May", "Jun",
            "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"
        ];
        const monthlyBuckets = Array.from({ length: 12 }, () => []);

        validRecords.forEach(item => {
            // Parse ISO date components explicitly to avoid local-time date shifts.
            const monthIndex = Number(item.date.slice(5, 7)) - 1;
            if (monthIndex >= 0 && monthIndex < 12) {
                monthlyBuckets[monthIndex].push(item.demand);
            }
        });

        const monthlyAverages = monthlyBuckets.map(values => {
            if (values.length === 0) return null;
            return values.reduce((sum, value) => sum + value, 0) / values.length;
        });

        if (monthlyCanvas) {
            historicalMonthlyChart = new Chart(monthlyCanvas, {
                type: "bar",
                data: {
                    labels: monthLabels,
                    datasets: [{
                        label: "Monthly Average Demand (MW)",
                        data: monthlyAverages,
                        backgroundColor: COLOR_YELLOW,
                        borderColor: COLOR_BLACK,
                        borderWidth: 1,
                        borderRadius: 5
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: { position: "bottom" },
                        tooltip: {
                            callbacks: {
                                label: context => context.raw === null
                                    ? "No observations in selected period"
                                    : `Average demand: ${formatNumber(context.raw, 2)} MW`
                            }
                        }
                    },
                    scales: {
                        x: { grid: { display: false } },
                        y: {
                            beginAtZero: true,
                            title: { display: true, text: "Average Demand (MW)" },
                            grid: { color: COLOR_GRID }
                        }
                    }
                }
            });
        }

        // --------------------------------------------------
        // DAY-OF-WEEK AVERAGE DEMAND
        // Monday to Sunday order, using the selected observations only.
        // --------------------------------------------------

        const weekdayLabels = [
            "Monday", "Tuesday", "Wednesday", "Thursday",
            "Friday", "Saturday", "Sunday"
        ];
        const weekdayBuckets = Array.from({ length: 7 }, () => []);

        validRecords.forEach(item => {
            const [year, month, day] = item.date.split("-").map(Number);
            const utcDay = new Date(Date.UTC(year, month - 1, day)).getUTCDay();
            const mondayFirstIndex = (utcDay + 6) % 7;
            weekdayBuckets[mondayFirstIndex].push(item.demand);
        });

        const weekdayAverages = weekdayBuckets.map(values => {
            if (values.length === 0) return null;
            return values.reduce((sum, value) => sum + value, 0) / values.length;
        });

        if (weekdayCanvas) {
            historicalWeekdayChart = new Chart(weekdayCanvas, {
                type: "bar",
                data: {
                    labels: weekdayLabels,
                    datasets: [{
                        label: "Average Demand by Weekday (MW)",
                        data: weekdayAverages,
                        backgroundColor: weekdayLabels.map((_, index) =>
                            index % 2 === 0 ? COLOR_YELLOW : COLOR_BLACK
                        ),
                        borderColor: COLOR_BLACK,
                        borderWidth: 1,
                        borderRadius: 5
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: { position: "bottom" },
                        tooltip: {
                            callbacks: {
                                label: context => context.raw === null
                                    ? "No observations in selected period"
                                    : `Average demand: ${formatNumber(context.raw, 2)} MW`
                            }
                        }
                    },
                    scales: {
                        x: { grid: { display: false } },
                        y: {
                            beginAtZero: true,
                            title: { display: true, text: "Average Demand (MW)" },
                            grid: { color: COLOR_GRID }
                        }
                    }
                }
            });
        }

        console.log(
            "Historical Analytics rendered successfully:",
            validRecords.length,
            "observations"
        );
    }

    // ==================================================
    // 5. HISTORICAL DATE FILTER
    // ==================================================

    const applyFilterButton = document.getElementById("applyFilter");

    if (applyFilterButton) {
        applyFilterButton.addEventListener("click", () => {
            const start = document.getElementById("startDate")?.value;
            const end = document.getElementById("endDate")?.value;
            const status = document.getElementById("historicalFilterStatus");

            if (!start || !end) {
                alert("Please select both start and end dates.");
                return;
            }

            if (start > end) {
                alert("Start date cannot be after end date.");
                return;
            }

            const filteredRecords = historicalRecords.filter(item => {
                const recordDate = dateOnly(item.date);
                return recordDate >= start && recordDate <= end;
            });

            // renderHistoricalChart updates all historical KPIs and charts,
            // including the empty state when the selected range has no records.
            renderHistoricalChart(filteredRecords);

            if (status && filteredRecords.length === 0) {
                status.textContent =
                    `No observations found between ${start} and ${end}.`;
            }
        });
    }

    // ==================================================
    // 6. FORECAST
    // ==================================================

    // ==================================================
    // LOAD COMPLETE DEMAND FORECAST
    // ==================================================

    async function loadForecast() {

    try {

        // Fetch forecast, historical summary and risk data.
        const results = await Promise.allSettled([

            apiRequest("/api/forecast/latest"),

            apiRequest("/api/dashboard/summary"),

            apiRequest("/api/risk/latest")

        ]);

        // Forecast is essential.
        if (results[0].status !== "fulfilled") {
            throw results[0].reason;
        }

        const forecast = results[0].value;

        // Summary and risk data can load independently.
        const summary =
            results[1].status === "fulfilled"
                ? results[1].value
                : null;

        const risk =
            results[2].status === "fulfilled"
                ? results[2].value
                : null;

        const predictedDemand =
            Number(forecast.predicted_demand_mw);

        if (!Number.isFinite(predictedDemand)) {
            throw new Error("Invalid forecast demand received.");
        }

        const forecastDate = forecast.forecast_date;

        // --------------------------------------------------
        // 1. UPDATE EXISTING OVERVIEW FORECAST
        // --------------------------------------------------

        const overviewDemand =
            document.getElementById("forecastDemand");

        const overviewDate =
            document.getElementById("forecastDate");

        if (overviewDemand) {
            overviewDemand.innerHTML =
                `${formatNumber(predictedDemand, 2)} <small>MW</small>`;
        }

        if (overviewDate) {
            overviewDate.textContent = forecastDate;
        }

        // --------------------------------------------------
        // 2. UPDATE MAIN FORECAST RESULT
        // --------------------------------------------------

        const mainDemand =
            document.getElementById("forecastMainDemand");

        const mainDate =
            document.getElementById("forecastDateMain");

        if (mainDemand) {
            mainDemand.textContent =
                `${formatNumber(predictedDemand, 2)} MW`;
        }

        if (mainDate) {
            mainDate.textContent = forecastDate;
        }

        // --------------------------------------------------
        // 3. UPDATE HISTORICAL AVERAGE
        // --------------------------------------------------

        const averageElement =
            document.getElementById("forecastHistoricalAverage");

        if (averageElement) {
            averageElement.textContent = summary
                ? formatNumber(summary.average_demand_mw, 2)
                : "Unavailable";
        }

        // --------------------------------------------------
        // 4. UPDATE RISK THRESHOLDS
        // --------------------------------------------------

        const highThreshold = risk
            ? Number(risk.high_threshold_mw)
            : NaN;

        const criticalThreshold = risk
            ? Number(risk.critical_threshold_mw)
            : NaN;

        const highElement =
            document.getElementById("forecastHighThreshold");

        const criticalElement =
            document.getElementById("forecastCriticalThreshold");

        if (highElement) {
            highElement.textContent =
                Number.isFinite(highThreshold)
                    ? formatNumber(highThreshold, 2)
                    : "Unavailable";
        }

        if (criticalElement) {
            criticalElement.textContent =
                Number.isFinite(criticalThreshold)
                    ? formatNumber(criticalThreshold, 2)
                    : "Unavailable";
        }

        // --------------------------------------------------
        // 5. CALCULATE MARGIN TO HIGH THRESHOLD
        // --------------------------------------------------

        const marginElement =
            document.getElementById("forecastHighMargin");

        if (marginElement) {

            if (Number.isFinite(highThreshold)) {

                const margin = highThreshold - predictedDemand;

                const marginText = Number.isFinite(margin)
                    ? `${formatNumber(Math.abs(margin), 2)} MW ${
                        margin >= 0 ? "below" : "above"
                    }`
                    : "Unavailable";

                marginElement.textContent = marginText;

            } else {
                marginElement.textContent = "Unavailable";
            }
        }

        // --------------------------------------------------
        // 6. UPDATE MODEL INFORMATION
        // --------------------------------------------------

        const modelName =
            document.getElementById("forecastModelName");

        const modelAlpha =
            document.getElementById("forecastModelAlpha");

        if (modelName) {
            modelName.textContent =
                forecast.model || "Unavailable";
        }

        if (modelAlpha) {
            modelAlpha.textContent =
                forecast.model_alpha !== null &&
                forecast.model_alpha !== undefined
                    ? forecast.model_alpha
                    : "Unavailable";
        }

        // --------------------------------------------------
        // 7. UPDATE RISK CLASSIFICATION
        // --------------------------------------------------

        const riskBadge =
            document.getElementById("forecastRiskBadge");

        const riskLevel = String(
            risk?.risk_level || risk?.risk_category || "Unavailable"
        ).toLowerCase();

        let riskClass = "normal";
        let riskLabel = "Risk unavailable";

        if (riskLevel.includes("critical")) {

            riskClass = "critical";
            riskLabel = "CRITICAL DEMAND";

        } else if (riskLevel.includes("high")) {

            riskClass = "high";
            riskLabel = "HIGH DEMAND";

        } else if (riskLevel.includes("normal")) {

            riskClass = "normal";
            riskLabel = "NORMAL DEMAND";
        }

        if (riskBadge) {
            riskBadge.className = `risk-badge ${riskClass}`;
            riskBadge.textContent = riskLabel;
        }

        // --------------------------------------------------
        // 8. FORECAST INTERPRETATION
        // --------------------------------------------------

        const interpretation =
            document.getElementById("forecastInterpretation");

        if (interpretation) {

            let message = "";

            if (
                risk &&
                Number.isFinite(highThreshold) &&
                Number.isFinite(criticalThreshold)
            ) {

                const highMargin = highThreshold - predictedDemand;

                const criticalMargin =
                    criticalThreshold - predictedDemand;

                if (riskClass === "normal") {

                    message =
                        `The predicted demand of ${formatNumber(
                            predictedDemand, 2
                        )} MW is ${formatNumber(
                            highMargin, 2
                        )} MW below the historical high-demand threshold ` +
                        `and ${formatNumber(
                            criticalMargin, 2
                        )} MW below the critical threshold. ` +
                        `The project classifies this forecast as NORMAL DEMAND.`;

                } else if (riskClass === "high") {

                    message =
                        `The predicted demand of ${formatNumber(
                            predictedDemand, 2
                        )} MW has reached or exceeded the historical ` +
                        `high-demand threshold. Enhanced demand monitoring ` +
                        `is recommended.`;

                } else {

                    message =
                        `The predicted demand of ${formatNumber(
                            predictedDemand, 2
                        )} MW has reached or exceeded the historical ` +
                        `critical-demand threshold. Review the advisory ` +
                        `and consider appropriate demand-management measures.`;
                }

            } else {

                message =
                    "Forecast loaded successfully. Risk thresholds " +
                    "are currently unavailable.";
            }

            interpretation.textContent = message;
        }

        // --------------------------------------------------
        // 9. DATA AS-OF DATE
        // --------------------------------------------------

        const asOfDate =
            document.getElementById("forecastAsOfDate");

        if (asOfDate) {
            asOfDate.textContent =
                summary?.latest_date || "Unavailable";
        }

        console.log("Complete forecast page loaded successfully.");

    } catch (error) {

        console.error("Forecast loading error:", error);

        const mainDemand =
            document.getElementById("forecastMainDemand");

        if (mainDemand) {
            mainDemand.textContent = "Forecast unavailable";
        }

    }
}


    // ==================================================
    // 7. RISK AND ENERGY ADVISORY
    // ==================================================

    

// ==================================================
// RISK MONITORING - DETAILED DEMAND RISK DASHBOARD
// ==================================================

async function loadRisk() {

    try {

        const data = await apiRequest("/api/risk/latest");

        const riskContent = document.getElementById("riskContent");
        const riskPage = document.getElementById("riskPageContent");

        const predicted = Number(data.predicted_demand_mw);
        const highThreshold = Number(data.high_threshold_mw);
        const criticalThreshold = Number(data.critical_threshold_mw);

        const validPredicted = Number.isFinite(predicted);
        const validHigh = Number.isFinite(highThreshold);
        const validCritical = Number.isFinite(criticalThreshold);

        const level = String(
            data.risk_level || data.risk_category || "Unknown"
        ).toLowerCase();

        let riskColor = "#16a34a";
        let riskBackground = "#effaf2";
        let riskLabel = "Normal";

        if (level.includes("critical")) {
            riskColor = "#dc2626";
            riskBackground = "#fef2f2";
            riskLabel = "Critical";
        } else if (level.includes("high")) {
            riskColor = "#d97706";
            riskBackground = "#fff7ed";
            riskLabel = "High";
        }

        // --------------------------------------------------
        // OVERVIEW RISK CARD
        // --------------------------------------------------

        const badge = document.createElement("span");

        badge.className = `risk-badge ${riskLabel.toLowerCase()}`;
        badge.textContent =
            data.risk_category || data.risk_level || "Unknown";

        const description = document.createElement("p");

        description.className = "risk-detail";

        description.textContent = validPredicted
            ? `Predicted demand: ${formatNumber(predicted, 2)} MW. ` +
              `High threshold: ${formatNumber(highThreshold, 2)} MW. ` +
              `Critical threshold: ${formatNumber(criticalThreshold, 2)} MW.`
            : "Demand forecast or risk threshold information is unavailable.";

        if (riskContent) {
            riskContent.replaceChildren(
                badge.cloneNode(true),
                description.cloneNode(true)
            );
        }

        // --------------------------------------------------
        // OVERVIEW ADVISORY CARD
        // --------------------------------------------------

        const advisoryContent =
            document.getElementById("advisoryContent");

        if (advisoryContent) {
            advisoryContent.textContent =
                data.advisory || "No advisory information available.";
        }

        // --------------------------------------------------
        // DETAILED RISK MONITORING PAGE
        // --------------------------------------------------

        if (!riskPage) return;

        riskPage.replaceChildren();

        // Helper: create a metric card.
        function createRiskMetric(label, value, unit) {

            const card = document.createElement("div");

            card.style.cssText = `
                background:#ffffff;
                border:1px solid #e5e7eb;
                border-radius:10px;
                padding:17px;
                min-width:0;
            `;

            const heading = document.createElement("div");

            heading.textContent = label;

            heading.style.cssText = `
                font-size:12px;
                color:#777;
                margin-bottom:10px;
            `;

            const result = document.createElement("strong");

            result.textContent =
                value === null || value === undefined ||
                !Number.isFinite(Number(value))
                    ? "Unavailable"
                    : `${formatNumber(value, 2)} ${unit}`;

            result.style.cssText = `
                display:block;
                font-size:21px;
                color:#171717;
                overflow-wrap:anywhere;
            `;

            card.append(heading, result);

            return card;
        }

        // --------------------------------------------------
        // STATUS SUMMARY
        // --------------------------------------------------

        const statusCard = document.createElement("div");

        statusCard.style.cssText = `
            background:${riskBackground};
            border:1px solid ${riskColor};
            border-left:5px solid ${riskColor};
            border-radius:10px;
            padding:19px;
            margin-bottom:20px;
        `;

        const statusHeading = document.createElement("div");

        statusHeading.textContent = "CURRENT DEMAND RISK STATUS";

        statusHeading.style.cssText = `
            font-size:12px;
            font-weight:700;
            letter-spacing:.5px;
            color:#666;
            margin-bottom:9px;
        `;

        const statusValue = document.createElement("div");

        statusValue.textContent =
            data.risk_category || data.risk_level || "Unknown";

        statusValue.style.cssText = `
            font-size:24px;
            font-weight:700;
            color:${riskColor};
            margin-bottom:9px;
        `;

        const statusDescription = document.createElement("p");

        statusDescription.textContent =
            data.advisory ||
            "Review predicted demand against the historical demand thresholds.";

        statusDescription.style.cssText = `
            font-size:14px;
            line-height:1.7;
            color:#444;
            margin:0;
        `;

        statusCard.append(
            statusHeading,
            statusValue,
            statusDescription
        );

        riskPage.appendChild(statusCard);

        // --------------------------------------------------
        // DEMAND METRIC CARDS
        // --------------------------------------------------

        const metricsGrid = document.createElement("div");

        metricsGrid.style.cssText = `
            display:grid;
            grid-template-columns:repeat(auto-fit,minmax(165px,1fr));
            gap:13px;
            margin-bottom:22px;
        `;

        metricsGrid.append(
            createRiskMetric(
                "Predicted Demand",
                validPredicted ? predicted : null,
                "MW"
            ),
            createRiskMetric(
                "High Demand Threshold",
                validHigh ? highThreshold : null,
                "MW"
            ),
            createRiskMetric(
                "Critical Demand Threshold",
                validCritical ? criticalThreshold : null,
                "MW"
            ),
            createRiskMetric(
                "Historical Average",
                5215.88,
                "MW"
            )
        );

        riskPage.appendChild(metricsGrid);

        // --------------------------------------------------
        // THRESHOLD COMPARISON
        // --------------------------------------------------

        const thresholdPanel = document.createElement("div");

        thresholdPanel.style.cssText = `
            background:#ffffff;
            border:1px solid #e5e7eb;
            border-radius:11px;
            padding:20px;
            margin-bottom:20px;
        `;

        const thresholdTitle = document.createElement("h3");

        thresholdTitle.textContent =
            "Demand Threshold Analysis";

        thresholdTitle.style.cssText = `
            font-size:18px;
            margin:0 0 8px;
            color:#171717;
        `;

        const thresholdDescription = document.createElement("p");

        thresholdDescription.textContent =
            "Compare the predicted demand with the historical high-demand and critical-demand thresholds.";

        thresholdDescription.style.cssText = `
            font-size:13px;
            color:#777;
            line-height:1.6;
            margin:0 0 20px;
        `;

        thresholdPanel.append(
            thresholdTitle,
            thresholdDescription
        );

        if (
            validPredicted &&
            validHigh &&
            validCritical &&
            criticalThreshold > 0 &&
            highThreshold <= criticalThreshold
        ) {

            const scale = document.createElement("div");

            scale.style.cssText = `
                position:relative;
                height:17px;
                background:#e5e7eb;
                border-radius:20px;
                margin:30px 0 38px;
            `;

            const progress = document.createElement("div");

            const progressWidth = Math.max(
                0,
                Math.min(
                    (predicted / criticalThreshold) * 100,
                    100
                )
            );

            progress.style.cssText = `
                width:${progressWidth}%;
                height:100%;
                background:${riskColor};
                border-radius:20px;
                transition:width .3s ease;
            `;

            scale.appendChild(progress);

            const highPosition =
                (highThreshold / criticalThreshold) * 100;

            const highMarker = document.createElement("div");

            highMarker.style.cssText = `
                position:absolute;
                left:${highPosition}%;
                top:-7px;
                height:31px;
                border-left:3px dashed #d97706;
            `;

            const criticalMarker = document.createElement("div");

            criticalMarker.style.cssText = `
                position:absolute;
                right:0;
                top:-7px;
                height:31px;
                border-left:3px dashed #dc2626;
            `;

            scale.append(highMarker, criticalMarker);

            thresholdPanel.appendChild(scale);

            const legend = document.createElement("div");

            legend.style.cssText = `
                display:flex;
                flex-wrap:wrap;
                gap:15px;
                font-size:12px;
                color:#555;
                margin-bottom:16px;
            `;

            legend.textContent =
                `● Predicted demand: ${formatNumber(predicted, 2)} MW     ` +
                `● High threshold: ${formatNumber(highThreshold, 2)} MW     ` +
                `● Critical threshold: ${formatNumber(criticalThreshold, 2)} MW`;

            thresholdPanel.appendChild(legend);

        } else {

            const unavailable = document.createElement("p");

            unavailable.textContent =
                "Threshold comparison is unavailable because one or more demand values are missing or invalid.";

            thresholdPanel.appendChild(unavailable);
        }

        riskPage.appendChild(thresholdPanel);

        // --------------------------------------------------
        // DISTANCE FROM THRESHOLDS
        // --------------------------------------------------

        const marginPanel = document.createElement("div");

        marginPanel.style.cssText = `
            background:#ffffff;
            border:1px solid #e5e7eb;
            border-radius:11px;
            padding:20px;
            margin-bottom:20px;
        `;

        const marginTitle = document.createElement("h3");

        marginTitle.textContent =
            "Demand Threshold Margins";

        marginTitle.style.cssText = `
            font-size:18px;
            margin:0 0 16px;
        `;

        marginPanel.appendChild(marginTitle);

        const marginGrid = document.createElement("div");

        marginGrid.style.cssText = `
            display:grid;
            grid-template-columns:repeat(auto-fit,minmax(180px,1fr));
            gap:12px;
        `;

        const marginItems = [
            {
                label: "Distance from High Threshold",
                value: validPredicted && validHigh
                    ? highThreshold - predicted
                    : null
            },
            {
                label: "Distance from Critical Threshold",
                value: validPredicted && validCritical
                    ? criticalThreshold - predicted
                    : null
            }
        ];

        marginItems.forEach(item => {

            const card = document.createElement("div");

            card.style.cssText = `
                background:#f8fafc;
                padding:15px;
                border-radius:9px;
            `;

            const label = document.createElement("div");

            label.textContent = item.label;

            label.style.cssText = `
                color:#777;
                font-size:12px;
                margin-bottom:8px;
            `;

            const value = document.createElement("strong");

            value.textContent =
                item.value === null
                    ? "Unavailable"
                    : `${formatNumber(Math.abs(item.value), 2)} MW ${
                        item.value >= 0 ? "below" : "above"
                    }`;

            value.style.cssText = `
                font-size:17px;
                color:${
                    item.value === null
                        ? "#777"
                        : item.value >= 0
                            ? "#15803d"
                            : "#dc2626"
                };
            `;

            card.append(label, value);

            marginGrid.appendChild(card);

        });

        marginPanel.appendChild(marginGrid);

        riskPage.appendChild(marginPanel);

        // --------------------------------------------------
        // RISK INTERPRETATION
        // --------------------------------------------------

        const interpretation = document.createElement("div");

        interpretation.style.cssText = `
            background:#f8fafc;
            border:1px solid #e5e7eb;
            border-radius:10px;
            padding:18px;
            margin-bottom:18px;
        `;

        const interpretationTitle = document.createElement("h3");

        interpretationTitle.textContent =
            "Risk Interpretation";

        interpretationTitle.style.cssText = `
            font-size:17px;
            margin:0 0 12px;
        `;

        const interpretationList = document.createElement("ul");

        interpretationList.style.cssText = `
            padding-left:20px;
            margin:0;
            color:#555;
            font-size:13px;
            line-height:2;
        `;

        [
            "Normal: predicted demand is below the historical high-demand threshold.",
            "High: predicted demand has reached the historical high-demand threshold.",
            "Critical: predicted demand has reached or exceeded the historical critical-demand threshold."
        ].forEach(text => {

            const item = document.createElement("li");

            item.textContent = text;

            interpretationList.appendChild(item);

        });

        interpretation.append(
            interpretationTitle,
            interpretationList
        );

        riskPage.appendChild(interpretation);

        // --------------------------------------------------
        // DATASET AND METHODOLOGY NOTE
        // --------------------------------------------------

        const note = document.createElement("div");

        note.style.cssText = `
            padding:14px;
            background:#fff8e6;
            border:1px solid #f3dfaa;
            border-radius:9px;
            color:#765b20;
            font-size:12px;
            line-height:1.7;
        `;

        note.textContent =
            "Methodology: Risk categories use historical demand thresholds. " +
            "Dataset coverage: 01 May 2022 to 18 September 2024. " +
            "These thresholds are analytical reference values, not official grid safety limits. " +
            "The forecast is historical demonstration data, not a live 2026 prediction.";

        riskPage.appendChild(note);

        console.log("Detailed Risk Monitoring loaded successfully.");

    } catch (error) {

        console.error("Risk loading error:", error);

        const riskPage =
            document.getElementById("riskPageContent");

        if (riskPage) {
            riskPage.textContent =
                "Unable to load Risk Monitoring. Check the risk API and Flask server.";
        }
    }
}


// ==================================================
// 7A. MULTIPLE ENERGY RECOMMENDATIONS
// ==================================================

async function loadEnergyRecommendations() {

    const container = document.getElementById(
        "advisoryPageContent"
    );

    if (!container) return;

    container.textContent = "Loading energy recommendations...";

    try {

        const data = await apiRequest(
            "/api/advisory/recommendations"
        );

        if (
            !Array.isArray(data.recommendations) ||
            data.status !== "success"
        ) {
            throw new Error(
                "Invalid recommendation API response."
            );
        }

        container.replaceChildren();

        // --------------------------------------------------
        // SUMMARY
        // --------------------------------------------------

        const summary = data.summary || {};

        const summaryGrid = document.createElement("div");

        summaryGrid.style.cssText = `
            display:grid;
            grid-template-columns:repeat(auto-fit,minmax(150px,1fr));
            gap:12px;
            margin-bottom:22px;
        `;

        const summaryItems = [
            {
                label: "Predicted Demand",
                value: summary.predicted_demand_mw,
                unit: "MW"
            },
            {
                label: "Historical Average",
                value: summary.average_demand_mw,
                unit: "MW"
            },
            {
                label: "Historical Maximum",
                value: summary.maximum_demand_mw,
                unit: "MW"
            },
            {
                label: "Recommendations",
                value: data.recommendation_count,
                unit: "Actions"
            }
        ];

        summaryItems.forEach(item => {

            const card = document.createElement("div");

            card.style.cssText = `
                background:#ffffff;
                border:1px solid #e5e5e5;
                border-radius:10px;
                padding:15px;
            `;

            const label = document.createElement("div");
            label.textContent = item.label;

            label.style.cssText = `
                font-size:12px;
                color:#777;
                margin-bottom:8px;
            `;

            const value = document.createElement("strong");

            value.textContent =
                item.value === null || item.value === undefined
                    ? "Unavailable"
                    : `${formatNumber(item.value, 2)} ${item.unit}`;

            value.style.cssText = `
                font-size:19px;
                color:#171717;
            `;

            card.append(label, value);
            summaryGrid.appendChild(card);

        });

        container.appendChild(summaryGrid);

        // --------------------------------------------------
        // SECTION HEADING
        // --------------------------------------------------

        const heading = document.createElement("h3");

        heading.textContent =
            "Recommended Energy Management Actions";

        heading.style.cssText = `
            font-size:19px;
            margin:10px 0 16px;
            color:#171717;
        `;

        container.appendChild(heading);

        // --------------------------------------------------
        // RECOMMENDATION CARDS
        // --------------------------------------------------

        const priorityColors = {
            Critical: {
                background: "#fff0f0",
                border: "#dc2626",
                text: "#991b1b"
            },
            High: {
                background: "#fff4e5",
                border: "#f59e0b",
                text: "#92400e"
            },
            Normal: {
                background: "#effaf2",
                border: "#16a34a",
                text: "#166534"
            },
            Planning: {
                background: "#eff6ff",
                border: "#3b82f6",
                text: "#1d4ed8"
            },
            Information: {
                background: "#f3f4f6",
                border: "#9ca3af",
                text: "#374151"
            }
        };

        data.recommendations.forEach((item, index) => {

            const colors =
                priorityColors[item.priority] ||
                priorityColors.Information;

            const card = document.createElement("article");

            card.style.cssText = `
                background:#ffffff;
                border:1px solid #e5e5e5;
                border-left:4px solid ${colors.border};
                border-radius:10px;
                padding:19px;
                margin-bottom:15px;
                box-shadow:0 2px 8px rgba(0,0,0,0.035);
            `;

            // Top row
            const topRow = document.createElement("div");

            topRow.style.cssText = `
                display:flex;
                justify-content:space-between;
                align-items:center;
                gap:10px;
                flex-wrap:wrap;
                margin-bottom:12px;
            `;

            const category = document.createElement("span");
            category.textContent = item.category || "General";

            category.style.cssText = `
                font-size:12px;
                font-weight:600;
                color:#666;
                text-transform:uppercase;
                letter-spacing:.4px;
            `;

            const priority = document.createElement("span");
            priority.textContent = item.priority || "Information";

            priority.style.cssText = `
                font-size:12px;
                font-weight:600;
                padding:5px 11px;
                border-radius:20px;
                background:${colors.background};
                color:${colors.text};
            `;

            topRow.append(category, priority);

            // Title
            const title = document.createElement("h4");

            title.textContent =
                `${index + 1}. ${item.title || "Energy recommendation"}`;

            title.style.cssText = `
                font-size:16px;
                color:#171717;
                margin:0 0 9px;
            `;

            // Recommendation message
            const message = document.createElement("p");

            message.textContent = item.message || "";

            message.style.cssText = `
                color:#444;
                font-size:14px;
                line-height:1.7;
                margin:0 0 12px;
            `;

            // Reason
            const reason = document.createElement("div");

            reason.style.cssText = `
                background:#f8f8f8;
                border-radius:7px;
                padding:11px;
                margin-bottom:10px;
                font-size:13px;
                line-height:1.6;
                color:#555;
            `;

            const reasonLabel = document.createElement("strong");
            reasonLabel.textContent = "Why this recommendation? ";

            const reasonText = document.createElement("span");
            reasonText.textContent = item.reason || "No additional explanation.";

            reason.append(reasonLabel, reasonText);

            // Supporting metric
            const metric = document.createElement("div");

            metric.style.cssText = `
                color:#555;
                font-size:12px;
                font-weight:600;
                margin-top:8px;
            `;

            metric.textContent = item.metric
                ? `Dataset evidence: ${item.metric}`
                : "Dataset evidence: Not available";

            card.append(
                topRow,
                title,
                message,
                reason,
                metric
            );

            container.appendChild(card);

        });

        // --------------------------------------------------
        // DATASET INFORMATION
        // --------------------------------------------------

        const datasetInfo = document.createElement("div");

        datasetInfo.style.cssText = `
            background:#f8f8f8;
            border:1px solid #e5e5e5;
            border-radius:9px;
            padding:15px;
            margin-top:20px;
            font-size:13px;
            line-height:1.7;
            color:#555;
        `;

        const datasetHeading = document.createElement("strong");
        datasetHeading.textContent = "Dataset Information";

        const datasetDetails = document.createElement("p");

        datasetDetails.style.margin = "8px 0";

        datasetDetails.textContent =
            `Dataset: ${data.dataset}. ` +
            `Records: ${formatNumber(data.total_records)}. ` +
            `Coverage: ${data.date_range.start} to ${data.date_range.end}.`;

        const disclaimer = document.createElement("p");

        disclaimer.style.margin = "8px 0 0";
        disclaimer.textContent = data.disclaimer || "";

        datasetInfo.append(
            datasetHeading,
            datasetDetails,
            disclaimer
        );

        container.appendChild(datasetInfo);

        console.log(
            "Energy recommendations loaded:",
            data.recommendation_count
        );

    } catch (error) {

        console.error(
            "Energy recommendation loading error:",
            error
        );

        container.textContent =
            "Unable to load energy recommendations. " +
            "Please check the recommendation API and Flask server.";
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

        // The current HTML already contains the Weather Analytics layout.
        // This helper safely leaves that static layout untouched.
        createWeatherLayout();

        // Load independent dashboard data in parallel.
        await Promise.allSettled([
        loadSummary(),
        loadDemandHistory(),
        loadForecast(),
        loadRisk(),
        loadEnergyRecommendations(),
        loadModelInsights()
    ]);

        // Load weather immediately only if its page is initially active.
        // Otherwise it is loaded lazily when the user opens Weather Analytics.
        const weatherPage = document.getElementById("weather");

        if (weatherPage && weatherPage.classList.contains("active")) {
            await loadWeatherAnalytics();
        }

        console.log("SmartEnergy frontend initialized.");
    }

    initializeDashboard();

});