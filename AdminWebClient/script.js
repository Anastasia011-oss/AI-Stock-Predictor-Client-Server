
// =====================================
// AI STOCK PREDICTOR - ADMIN PANEL
// =====================================

const SERVER_URL = "http://127.0.0.1:8000";

let experiments = [];
let editingExperimentId = null;


// =====================================
// HELPERS
// =====================================

function escapeHTML(value) {

    return String(value ?? "").replace(/[&<>"']/g, char => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#039;"
    })[char]);

}


function setMessage(elementId, message, isError = false) {

    const element = document.getElementById(elementId);

    element.textContent = message;

    element.classList.toggle("error", isError);

}


function setLoadingStatus(message) {

    document.getElementById("testStatus").textContent = message;

}


async function apiRequest(endpoint, method = "GET", data = null) {

    const options = {
        method: method,
        headers: {}
    };

    if (data !== null) {

        options.headers["Content-Type"] = "application/json";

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

        throw new Error("Invalid server response.");

    }

    if (!response.ok) {

        throw new Error(
            result.detail || result.message || "Server request failed."
        );

    }

    return result;

}


// =====================================
// SERVER CONNECTION
// =====================================

async function checkServer() {

    const dot = document.getElementById("serverDot");
    const status = document.getElementById("serverStatus");

    try {

        await apiRequest("/health");

        dot.classList.remove("offline");
        dot.classList.add("online");

        status.textContent = "Server connected";

    } catch (error) {

        dot.classList.remove("online");
        dot.classList.add("offline");

        status.textContent = "Server disconnected";

    }

}


// =====================================
// LOAD EXPERIMENTS
// =====================================

async function loadExperiments() {

    const list = document.getElementById("experimentList");

    list.innerHTML = `
        <div class="empty-state">
            Loading experiments...
        </div>
    `;

    try {

        const response = await apiRequest(
            "/admin/experiments"
        );

        experiments = response.experiments || [];

        renderExperiments();

        updateStatistics();

        updateExperimentSelects();

    } catch (error) {

        list.innerHTML = `
            <div class="empty-state">
                ${escapeHTML(error.message)}
            </div>
        `;

    }

}


// =====================================
// RENDER EXPERIMENTS
// =====================================

function renderExperiments() {

    const list = document.getElementById("experimentList");

    if (experiments.length === 0) {

        list.innerHTML = `
            <div class="empty-state">
                No experiments created yet.
                Click "New experiment" to create one.
            </div>
        `;

        return;

    }

    list.innerHTML = "";

    experiments.forEach(experiment => {

        const buckets = experiment.buckets || [];

        let bucketHTML = "";

        buckets.forEach((bucket, index) => {

            const percentage = Number(bucket.percentage) || 0;

            const model = bucket.parameters?.model_name || "Unknown model";

            const group = index === 0 ? "A" : index === 1 ? "B" : String(index + 1);

            const colorClass = index === 0 ? "group-a" : "group-b";

            bucketHTML += `
                <div class="bucket-row">
                    <span>Group ${group} — ${escapeHTML(model)}</span>
                    <strong>${percentage}%</strong>
                </div>

                <div class="progress-bar">
                    <div
                        class="progress-fill ${colorClass}"
                        style="width: ${percentage}%"
                    ></div>
                </div>
            `;

        });

        const card = document.createElement("div");

        card.className = "experiment-card";

        card.innerHTML = `
            <div class="experiment-card-header">

                <div>
                    <h4>${escapeHTML(experiment.id)}</h4>

                    <p>
                        New users only:
                        ${experiment.new_users_only ? "Yes" : "No"}
                    </p>
                </div>

                <span class="admin-badge">CONFIGURED</span>

            </div>

            ${bucketHTML}

            <div class="experiment-actions">

                <button
                    class="secondary-button small-button"
                    data-action="edit"
                    data-id="${escapeHTML(experiment.id)}"
                >
                    Edit
                </button>

                <button
                    class="secondary-button small-button"
                    data-action="test"
                    data-id="${escapeHTML(experiment.id)}"
                >
                    Test models
                </button>

                <button
                    class="delete-button small-button"
                    data-action="delete"
                    data-id="${escapeHTML(experiment.id)}"
                >
                    Delete
                </button>

            </div>
        `;

        list.appendChild(card);

    });

}


document.getElementById("experimentList").addEventListener(
    "click",
    async function(event) {

        const button = event.target.closest("button[data-action]");

        if (!button) {
            return;
        }

        const action = button.dataset.action;
        const id = button.dataset.id;

        if (action === "edit") {
            editExperiment(id);
        }

        if (action === "test") {

            document.getElementById("testExperiment").value = id;

            document.getElementById("testCompany").scrollIntoView({
                behavior: "smooth",
                block: "center"
            });

        }

        if (action === "delete") {
            await deleteExperiment(id);
        }

    }
);


// =====================================
// STATISTICS
// =====================================

function updateStatistics() {

    document.getElementById("totalExperiments").textContent =
        experiments.length;

    document.getElementById("configuredExperiments").textContent =
        experiments.length;

}


// =====================================
// EXPERIMENT SELECTS
// =====================================

function updateExperimentSelects() {

    const selects = [
        document.getElementById("assignExperiment"),
        document.getElementById("testExperiment")
    ];

    selects.forEach(select => {

        const previousValue = select.value;

        select.innerHTML = `
            <option value="">Select experiment</option>
        `;

        experiments.forEach(experiment => {

            const option = document.createElement("option");

            option.value = experiment.id;
            option.textContent = experiment.id;

            select.appendChild(option);

        });

        if (experiments.some(item => item.id === previousValue)) {
            select.value = previousValue;
        }

    });

}


// =====================================
// NEW EXPERIMENT
// =====================================

function newExperiment() {

    editingExperimentId = null;

    document.getElementById("experimentId").value =
        "stock_forecast_models";

    const config = {

        id: "stock_forecast_models",

        buckets: [

            {
                percentage: 50,

                parameters: {
                    model_name: "Chronos-T5 Small"
                }

            },

            {
                percentage: 50,

                parameters: {
                    model_name: "Chronos-Bolt Small"
                }

            }

        ],

        new_users_only: true

    };

    document.getElementById("configEditor").value =
        JSON.stringify(config, null, 4);

    setMessage(
        "editorStatus",
        "New experiment configuration is ready."
    );

    document.getElementById("experimentId").scrollIntoView({
        behavior: "smooth",
        block: "center"
    });

}


// =====================================
// EDIT EXPERIMENT
// =====================================

function editExperiment(experimentId) {

    const experiment = experiments.find(
        item => item.id === experimentId
    );

    if (!experiment) {
        return;
    }

    editingExperimentId = experimentId;

    document.getElementById("experimentId").value =
        experiment.id;

    document.getElementById("configEditor").value =
        JSON.stringify(experiment, null, 4);

    setMessage(
        "editorStatus",
        "Experiment loaded for editing."
    );

    document.getElementById("experimentId").scrollIntoView({
        behavior: "smooth",
        block: "center"
    });

}


// =====================================
// FORMAT JSON
// =====================================

function formatJSON() {

    const editor = document.getElementById("configEditor");

    try {

        const config = JSON.parse(editor.value);

        editor.value = JSON.stringify(
            config,
            null,
            4
        );

        setMessage(
            "editorStatus",
            "JSON formatted successfully."
        );

    } catch (error) {

        setMessage(
            "editorStatus",
            "Invalid JSON: " + error.message,
            true
        );

    }

}


// =====================================
// SAVE EXPERIMENT
// =====================================

async function saveExperiment() {

    const id = document.getElementById("experimentId").value.trim();

    const editor = document.getElementById("configEditor");

    if (!id) {

        setMessage(
            "editorStatus",
            "Enter experiment ID.",
            true
        );

        return;

    }

    let config;

    try {

        config = JSON.parse(editor.value);

    } catch (error) {

        setMessage(
            "editorStatus",
            "Invalid JSON: " + error.message,
            true
        );

        return;

    }

    config.id = id;

    if (editingExperimentId && editingExperimentId !== id) {

        setMessage(
            "editorStatus",
            "Editing an existing experiment cannot change its ID.",
            true
        );

        return;

    }

    const exists = experiments.some(
        item => item.id === id
    );

    const method = exists ? "PUT" : "POST";

    const endpoint = exists
        ? "/admin/experiments/" + encodeURIComponent(id)
        : "/admin/experiments";

    try {

        await apiRequest(
            endpoint,
            method,
            {
                config: config
            }
        );

        editingExperimentId = id;

        setMessage(
            "editorStatus",
            "Experiment saved successfully."
        );

        await loadExperiments();

    } catch (error) {

        setMessage(
            "editorStatus",
            error.message,
            true
        );

    }

}


// =====================================
// DELETE EXPERIMENT
// =====================================

async function deleteExperiment(experimentId) {

    const confirmed = confirm(
        "Delete experiment " + experimentId + "?"
    );

    if (!confirmed) {
        return;
    }

    try {

        await apiRequest(
            "/admin/experiments/" +
            encodeURIComponent(experimentId),
            "DELETE"
        );

        if (editingExperimentId === experimentId) {
            editingExperimentId = null;

            document.getElementById("experimentId").value = "";
            document.getElementById("configEditor").value = "";
        }

        await loadExperiments();

        setMessage(
            "editorStatus",
            "Experiment deleted successfully."
        );

    } catch (error) {

        setMessage(
            "editorStatus",
            error.message,
            true
        );

    }

}


// =====================================
// MANUAL USER ASSIGNMENT
// =====================================

async function assignUser() {

    const experimentId =
        document.getElementById("assignExperiment").value;

    const userId =
        document.getElementById("userId").value.trim();

    const bucketIndex =
        Number(document.getElementById("bucketIndex").value);

    const resultBox =
        document.getElementById("assignmentResult");

    if (!experimentId || !userId) {

        resultBox.textContent =
            "Select an experiment and enter User ID.";

        return;

    }

    try {

        const response = await apiRequest(

            "/admin/experiments/" +
            encodeURIComponent(experimentId) +
            "/assign",

            "POST",

            {
                user_id: userId,
                bucket_index: bucketIndex
            }

        );

        const group = String.fromCharCode(
            65 + response.bucket_index
        );

        const model =
            response.parameters?.model_name || "Unknown model";

        resultBox.textContent =
            "User: " + response.user_id +
            " | Group: " + group +
            " | Model: " + model;

    } catch (error) {

        resultBox.textContent = error.message;

    }

}


// =====================================
// TEST EXPERIMENT
// =====================================

async function testExperiment() {

    const experimentId =
        document.getElementById("testExperiment").value;

    const ticker =
        document.getElementById("testCompany").value;

    const table =
        document.getElementById("resultsTable");

    if (!experimentId) {

        setLoadingStatus("Please select an experiment.");

        return;

    }

    setLoadingStatus(
        "Testing both AI models. This may take some time..."
    );

    table.innerHTML = `
        <tr>
            <td colspan="7" class="empty-cell">
                Running model comparison...
            </td>
        </tr>
    `;

    try {

        const response = await apiRequest(

            "/admin/experiments/" +
            encodeURIComponent(experimentId) +
            "/test",

            "POST",

            {
                ticker: ticker
            }

        );

        renderTestResults(response.results || []);

        setLoadingStatus(
            "Model comparison completed successfully."
        );

    } catch (error) {

        table.innerHTML = `
            <tr>
                <td colspan="7" class="empty-cell">
                    ${escapeHTML(error.message)}
                </td>
            </tr>
        `;

        setLoadingStatus(
            "Testing failed: " + error.message
        );

    }

}


function renderTestResults(results) {

    const table =
        document.getElementById("resultsTable");

    if (!results.length) {

        table.innerHTML = `
            <tr>
                <td colspan="7" class="empty-cell">
                    No results returned.
                </td>
            </tr>
        `;

        return;

    }

    table.innerHTML = "";

    results.forEach(result => {

        const row = document.createElement("tr");

        row.innerHTML = `

            <td>${escapeHTML(result["Компанія"])}</td>

            <td class="model-name">
                ${escapeHTML(result["Модель"])}
            </td>

            <td>${escapeHTML(result["MAE"])}</td>

            <td>${escapeHTML(result["RMSE"])}</td>

            <td>${escapeHTML(result["MAPE, %"])}%</td>

            <td>
                ${escapeHTML(result["Час прогнозу, сек"])} s
            </td>

            <td>
                ${escapeHTML(result["Час завантаження, сек"])} s
            </td>

        `;

        table.appendChild(row);

    });

}


async function initializeAdminPanel() {

    await checkServer();

    await loadExperiments();

}



initializeAdminPanel();



setInterval(checkServer, 10000);
