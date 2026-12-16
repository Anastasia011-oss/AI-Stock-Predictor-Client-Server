const SERVER_URL = "http://127.0.0.1:8000";

const USER_ID = "user1";

let stockChart = null;
let historyData = null;
let loadedTicker = null;


function getTicker() {
    return document.getElementById("company").value;
}


function setStatus(message) {
    document.getElementById("status").textContent = message;
}


function showResults(message) {
    document.getElementById("results").textContent = message;
}


function showTokenBalance(balance) {

    let tokenElement = document.getElementById("tokenBalance");

    if (!tokenElement) {

        tokenElement = document.createElement("div");

        tokenElement.id = "tokenBalance";

        tokenElement.style.margin = "10px 0";
        tokenElement.style.padding = "12px";
        tokenElement.style.background = "#003047";
        tokenElement.style.borderRadius = "8px";
        tokenElement.style.color = "#00d9ff";
        tokenElement.style.fontWeight = "bold";

        const statusElement = document.getElementById("status");

        statusElement.parentNode.insertBefore(
            tokenElement,
            statusElement
        );
    }

    tokenElement.textContent =
        "AI Tokens: " + balance;
}


// SEND REQUEST TO FASTAPI

async function sendRequest(endpoint, data = null) {

    const options = {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        }
    };

    if (data !== null) {
        options.body = JSON.stringify(data);
    }

    const response = await fetch(
        SERVER_URL + endpoint,
        options
    );

    let result;

    try {
        result = await response.json();
    } catch {
        throw new Error("Server returned an invalid response.");
    }

    if (!response.ok) {
        throw new Error(
            result.detail || "Request failed."
        );
    }

    return result;
}


// GET REQUEST

async function getRequest(endpoint) {

    const response = await fetch(
        SERVER_URL + endpoint
    );

    let result;

    try {
        result = await response.json();
    } catch {
        throw new Error("Server returned an invalid response.");
    }

    if (!response.ok) {
        throw new Error(
            result.detail || "Request failed."
        );
    }

    return result;
}


// LOAD USER TOKEN BALANCE

async function loadTokenBalance() {

    try {

        const response = await getRequest(
            "/tokens/" + encodeURIComponent(USER_ID)
        );

        showTokenBalance(response.balance);

    } catch (error) {

        showTokenBalance("Unavailable");

        console.error(
            "Could not load token balance:",
            error.message
        );
    }
}


// CHECK SERVER CONNECTION

async function checkServer() {

    const statusText = document.getElementById("serverStatus");
    const indicator = document.getElementById("statusIndicator");

    try {

        const response = await fetch(
            SERVER_URL + "/health"
        );

        if (!response.ok) {
            throw new Error("Server is unavailable.");
        }

        statusText.textContent = "Server connected";

        indicator.classList.remove("offline");
        indicator.classList.add("online");

    } catch (error) {

        statusText.textContent = "Server disconnected";

        indicator.classList.remove("online");
        indicator.classList.add("offline");

    }
}


// UPDATE STATISTICS

function updateStatistics(ticker, price, records) {

    document.getElementById("companyValue").textContent = ticker;

    document.getElementById("priceValue").textContent =
        "$" + Number(price).toFixed(2);

    document.getElementById("recordsValue").textContent = records;
}


// DRAW STOCK CHART

function drawChart(history, forecast = null) {

    const labels = history.map(
        item => item.date
    );

    const actualPrices = history.map(
        item => Number(item.Close)
    );

    const datasets = [
        {
            label: "Historical price",
            data: actualPrices,
            borderColor: "#00d9ff",
            backgroundColor: "rgba(0, 217, 255, 0.1)",
            borderWidth: 2,
            pointRadius: 0,
            tension: 0.3
        }
    ];

    let chartLabels = [...labels];

    if (forecast !== null && forecast.length > 0) {

        const forecastLabels = forecast.map(
            item => item.date
        );

        const forecastPrices = forecast.map(
            item => Number(item.price)
        );

        chartLabels = [
            ...labels,
            ...forecastLabels
        ];

        const forecastLine = [
            ...Array(actualPrices.length - 1).fill(null),
            actualPrices[actualPrices.length - 1],
            ...forecastPrices
        ];

        datasets.push({
            label: "AI forecast",
            data: forecastLine,
            borderColor: "#60d48c",
            backgroundColor: "transparent",
            borderDash: [6, 5],
            borderWidth: 2,
            pointRadius: 4,
            tension: 0.3
        });
    }

    const context = document.getElementById("stockChart");

    if (stockChart !== null) {
        stockChart.destroy();
    }

    stockChart = new Chart(context, {

        type: "line",

        data: {
            labels: chartLabels,
            datasets: datasets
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
                    labels: {
                        color: "#ffffff"
                    }
                }

            },

            scales: {

                x: {
                    ticks: {
                        color: "#a8b8c8",
                        maxTicksLimit: 10
                    },

                    grid: {
                        color: "rgba(255,255,255,0.05)"
                    }
                },

                y: {
                    ticks: {
                        color: "#a8b8c8"
                    },

                    title: {
                        display: true,
                        text: "Price (USD)",
                        color: "#ffffff"
                    },

                    grid: {
                        color: "rgba(255,255,255,0.05)"
                    }
                }

            }

        }

    });

}


// LOAD HISTORICAL STOCK DATA

async function loadStockData() {

    const ticker = getTicker();

    setStatus("Downloading historical stock data...");
    showResults("Please wait. Loading data from server...");

    try {

        const response = await sendRequest(
            "/stock-data",
            {
                ticker: ticker
            }
        );

        historyData = response.history;
        loadedTicker = ticker;

        drawChart(historyData);

        updateStatistics(
            ticker,
            response.last_price,
            response.records
        );

        let output =
            "STOCK DATA\n\n" +
            "Company: " + ticker + "\n" +
            "Records: " + response.records + "\n" +
            "Last closing price: $" +
            Number(response.last_price).toFixed(2) + "\n";

        if (historyData.length > 0) {

            output +=
                "First date: " + historyData[0].date + "\n" +
                "Last date: " +
                historyData[historyData.length - 1].date;

        }

        showResults(output);

        setStatus("Historical data successfully loaded.");

    } catch (error) {

        setStatus("Data download failed.");
        showResults(error.message);

    }

}


// GENERATE AI FORECAST WITH TOKENS

async function runForecast() {

    const ticker = getTicker();

    if (!historyData || loadedTicker !== ticker) {

        setStatus("Load data for the selected company first.");

        showResults(
            "Please click Load stock data before generating a forecast."
        );

        return;
    }

    const horizon = Number(
        document.getElementById("horizon").value
    );

    const modelName = document.getElementById("model").value;

    setStatus("AI model is generating a forecast...");
    showResults("Please wait. Forecast is being generated...");

    try {

        const response = await sendRequest(
            "/forecast",
            {
                ticker: ticker,
                horizon: horizon,
                model_name: modelName,
                user_id: USER_ID
            }
        );

        historyData = response.history;

        drawChart(
            response.history,
            response.forecast
        );

        updateStatistics(
            ticker,
            response.last_price,
            response.history.length
        );

        // UPDATE TOKEN BALANCE

        showTokenBalance(response.token_balance);

        let output =
            "AI STOCK FORECAST\n\n" +
            "Company: " + ticker + "\n" +
            "AI Model: " + modelName + "\n" +
            "Forecast period: " + horizon + " days\n" +
            "Last actual price: $" +
            Number(response.last_price).toFixed(2) +
            "\n\n";

        output +=
            "TOKENS USED: " + response.tokens_spent + "\n" +
            "REMAINING TOKENS: " + response.token_balance +
            "\n\n";

        output +=
            "DATE          FORECAST       CHANGE       CHANGE %\n";

        response.forecast.forEach(item => {

            output +=
                item.date + "   " +
                "$" + Number(item.price).toFixed(2) + "   " +
                Number(item.change).toFixed(2) + "   " +
                Number(item.percent).toFixed(2) + "%\n";

        });

        showResults(output);

        setStatus("Forecast completed successfully.");

    } catch (error) {

        setStatus("Forecast failed.");
        showResults(error.message);

        // Refresh balance even if the request failed

        await loadTokenBalance();

    }

}


// COMPARE AI MODELS

async function compareModels() {

    const ticker = getTicker();

    setStatus("Comparing AI models...");
    showResults("Please wait. Comparing models...");

    try {

        const response = await sendRequest(
            "/compare-models",
            {
                ticker: ticker
            }
        );

        const results = response.results;

        showResults(
            "MODEL COMPARISON\n\n" +
            JSON.stringify(results, null, 4)
        );

        setStatus("Model comparison completed successfully.");

    } catch (error) {

        setStatus("Model comparison failed.");
        showResults(error.message);

    }

}


// COMPARE ALL COMPANIES

async function compareAll() {

    setStatus("Comparing all companies...");
    showResults("Please wait. Comparing Apple, Microsoft and NVIDIA...");

    try {

        const response = await sendRequest(
            "/compare-all"
        );

        const results = response.results;

        showResults(
            "COMPARISON OF ALL COMPANIES\n\n" +
            JSON.stringify(results, null, 4)
        );

        setStatus("All companies compared successfully.");

    } catch (error) {

        setStatus("Comparison failed.");
        showResults(error.message);

    }

}



async function initializeApp() {

    await checkServer();

    await loadTokenBalance();

}




initializeApp();


setInterval(checkServer, 10000);
