const dot = document.querySelector("#health-dot");
const healthLabel = document.querySelector("#health-label");
const submit = document.querySelector("#submit");
const providerSelect = document.querySelector("#provider");
const modelSelect = document.querySelector("#model");
const modelDetail = document.querySelector("#model-detail");
const activeProvider = document.querySelector("#active-provider");
const activeModel = document.querySelector("#active-model");
const scenarioSelect = document.querySelector("#scenario");
const question = document.querySelector("#question");
const result = document.querySelector("#result");
const responseModel = document.querySelector("#response-model");
const tracePanel = document.querySelector("#trace-panel");
const evidencePanel = document.querySelector("#evidence-panel");
const traceContainer = document.querySelector("#trace");
const evidenceContainer = document.querySelector("#evidence");
const evidenceCount = document.querySelector("#evidence-count");
const evaluationPanel = document.querySelector("#evaluation-panel");
const evaluationContainer = document.querySelector("#evaluation");
const evaluationScore = document.querySelector("#evaluation-score");
let scenarios = [];
let modelCatalog = null;

function escapeHtml(value) {
  const node = document.createElement("div");
  node.textContent = String(value ?? "");
  return node.innerHTML;
}

async function checkHealth() {
  try {
    const response = await fetch("/health/ready");
    const body = await response.json();
    dot.classList.add(response.ok ? "ok" : "bad");
    healthLabel.textContent = body.provider?.detail ?? body.status;
  } catch {
    dot.classList.add("bad");
    healthLabel.textContent = "Application is unreachable";
  }
}

async function loadScenarios() {
  const response = await fetch("/api/scenarios");
  scenarios = await response.json();
  scenarioSelect.innerHTML = scenarios
    .map((item) => `<option value="${escapeHtml(item.id)}">${escapeHtml(item.title)}</option>`)
    .join("");
  updateSelectedScenario();
}

function formatBytes(bytes) {
  if (!bytes) return "";
  const units = ["B", "KB", "MB", "GB", "TB"];
  const index = Math.min(Math.floor(Math.log(bytes) / Math.log(1024)), units.length - 1);
  return `${(bytes / (1024 ** index)).toFixed(index > 2 ? 1 : 0)} ${units[index]}`;
}

function selectedProvider() {
  return modelCatalog?.providers.find((item) => item.id === providerSelect.value);
}

function updateModels(preferredModel = null) {
  const provider = selectedProvider();
  const models = provider?.models ?? [];
  modelSelect.innerHTML = models.map((item) => {
    const size = item.size_bytes ? ` · ${formatBytes(item.size_bytes)}` : "";
    const location = item.local ? "local" : "API";
    return `<option value="${escapeHtml(item.id)}">${escapeHtml(item.label)} · ${location}${size}</option>`;
  }).join("");
  if (preferredModel && models.some((item) => item.id === preferredModel)) {
    modelSelect.value = preferredModel;
  }
  modelSelect.disabled = models.length === 0;
  submit.disabled = models.length === 0;
  modelDetail.textContent = provider?.detail ?? "No provider selected.";
  activeProvider.textContent = provider?.label ?? providerSelect.value;
  activeModel.textContent = modelSelect.value || "no model";
}

async function loadModelCatalog() {
  const response = await fetch("/api/model-catalog");
  if (!response.ok) throw new Error("Unable to load the model catalog");
  modelCatalog = await response.json();
  providerSelect.innerHTML = modelCatalog.providers.map((item) =>
    `<option value="${escapeHtml(item.id)}" ${item.available ? "" : "disabled"}>${escapeHtml(item.label)}${item.available ? "" : " · unavailable"}</option>`
  ).join("");
  const defaultOption = modelCatalog.providers.find(
    (item) => item.id === modelCatalog.default_provider && item.available
  );
  const fallback = modelCatalog.providers.find((item) => item.available);
  providerSelect.value = (defaultOption ?? fallback)?.id ?? "";
  providerSelect.disabled = !fallback;
  updateModels(defaultOption ? modelCatalog.default_model : null);
}

function updateSelectedScenario() {
  const selected = scenarios.find((item) => item.id === scenarioSelect.value);
  if (selected) question.value = selected.default_question;
}

function renderTrace(steps) {
  traceContainer.innerHTML = steps.map((step) => `
    <article class="trace-card">
      <strong>${step.sequence}. ${escapeHtml(step.tool)}</strong>
      <span>${escapeHtml(step.input_summary)}</span>
      <span>${escapeHtml(step.detail)}</span>
    </article>`).join("");
  tracePanel.hidden = false;
}

function renderEvidence(items) {
  evidenceCount.textContent = `${items.length} items`;
  evidenceContainer.innerHTML = items.map((item) => `
    <article class="evidence-card">
      <span class="evidence-kind">${escapeHtml(item.id)} · ${escapeHtml(item.kind)}</span>
      <strong>${escapeHtml(item.title)}</strong>
      <p>${escapeHtml(item.summary)}</p>
      <span>${escapeHtml(item.source)}${item.observed_at ? ` · ${escapeHtml(item.observed_at)}` : ""}</span>
    </article>`).join("");
  evidencePanel.hidden = false;
}

function renderEvaluation(evaluation) {
  if (!evaluation) return;
  evaluationScore.textContent = `${evaluation.score}/100 · ${evaluation.grade}`;
  evaluationContainer.innerHTML = evaluation.metrics.map((metric) => `
    <article class="trace-card">
      <strong>${escapeHtml(metric.name.replaceAll("_", " "))}</strong>
      <div class="metric-bar"><i style="width:${metric.score * 100}%"></i></div>
      <span>${Math.round(metric.score * 100)}% · ${escapeHtml(metric.detail)}</span>
    </article>`).join("");
  evaluationPanel.hidden = false;
}

scenarioSelect.addEventListener("change", updateSelectedScenario);
providerSelect.addEventListener("change", () => updateModels());
modelSelect.addEventListener("change", () => {
  activeModel.textContent = modelSelect.value;
});

submit.addEventListener("click", async () => {
  submit.disabled = true;
  result.textContent = "Running bounded evidence collection…";
  responseModel.textContent = "";
  tracePanel.hidden = true;
  evidencePanel.hidden = true;
  evaluationPanel.hidden = true;
  try {
    const response = await fetch("/api/investigations", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        scenario_id: scenarioSelect.value,
        question: question.value,
        generate_report: true,
        provider: providerSelect.value,
        model: modelSelect.value,
      }),
    });
    const body = await response.json();
    if (!response.ok) throw new Error(body.detail ?? "Request failed");
    result.textContent = body.report?.content ?? body.report_error ?? body.provisional_summary;
    responseModel.textContent = body.report
      ? `${body.report.provider} / ${body.report.model}`
      : body.investigation_id.slice(0, 8);
    renderTrace(body.trace);
    renderEvidence(body.evidence);
    renderEvaluation(body.evaluation);
  } catch (error) {
    result.textContent = `Unable to complete the investigation: ${error.message}`;
  } finally {
    submit.disabled = false;
  }
});

checkHealth();
loadScenarios();
loadModelCatalog().catch((error) => {
  modelDetail.textContent = error.message;
  providerSelect.disabled = true;
  modelSelect.disabled = true;
  submit.disabled = true;
});
