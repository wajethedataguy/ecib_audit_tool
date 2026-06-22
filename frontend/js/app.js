const state = {
  poller: null,
  currentScreen: "dashboard"
};

const titles = {
  dashboard: ["Dashboard", "Audit engine status and recent activity"],
  ingestion: ["Data Ingestion", "Upload raw files or load split month folders"],
  workspace: ["Workspace Manager", "Registry, hashes, and processing status"],
  splitting: ["Splitting Module", "Create per-record-type datasets from raw ECIB files"],
  configuration: ["Audit Configuration", "Review all available observations"],
  execution: ["Audit Execution", "Run the complete engine and monitor progress"],
  results: ["Results Dashboard", "Review summaries and exception detail"],
  export: ["Excel Export", "Generate the final workbook using the existing exporter"],
  logs: ["Application Logs", "Search system, audit, and error logs"]
};

document.addEventListener("DOMContentLoaded", () => {
  bindNavigation();
  bindActions();
  refreshAll();
});

function bindNavigation() {
  document.querySelectorAll(".nav-item, [data-screen-jump]").forEach((btn) => {
    btn.addEventListener("click", () => showScreen(btn.dataset.screen || btn.dataset.screenJump));
  });
}

function showScreen(screen) {
  state.currentScreen = screen;
  document.querySelectorAll(".screen").forEach((el) => el.classList.toggle("active", el.id === screen));
  document.querySelectorAll(".nav-item").forEach((el) => el.classList.toggle("active", el.dataset.screen === screen));
  document.getElementById("screen-title").textContent = titles[screen][0];
  document.getElementById("screen-subtitle").textContent = titles[screen][1];
  if (screen === "results") refreshResults();
  if (screen === "logs") loadLogs();
}

function bindActions() {
  byId("refresh-btn").addEventListener("click", refreshAll);
  byId("select-raw-btn").addEventListener("click", selectRawFiles);
  byId("select-folder-btn").addEventListener("click", selectSplitFolder);
  byId("split-btn").addEventListener("click", splitPending);
  byId("run-audit-btn").addEventListener("click", runAudit);
  byId("run-all-config-btn").addEventListener("click", () => { showScreen("execution"); runAudit(); });
  byId("run-selected-btn").addEventListener("click", () => { showScreen("execution"); runAudit(); });
  byId("open-reports-btn").addEventListener("click", () => api.call("open_report_folder"));
  byId("export-all-btn").addEventListener("click", () => { showScreen("execution"); runAudit(); });
  byId("apply-filters-btn").addEventListener("click", loadExceptions);
  byId("load-logs-btn").addEventListener("click", loadLogs);
}

async function refreshAll() {
  try {
    const data = await api.call("get_dashboard_state");
    renderDashboard(data);
    renderFiles(data.files || []);
    renderWorkspace(data.files || []);
    renderReports(data.reports || []);
    const observations = await api.call("get_observations");
    renderObservations(observations);
  } catch (err) {
    setStatus("Unavailable", "high");
  }
}

function renderDashboard(data) {
  const engine = data.engine || {};
  byId("metric-engine").textContent = engine.status || "-";
  byId("metric-observations").textContent = engine.observations || 34;
  byId("metric-files").textContent = (data.files || []).length;
  byId("metric-reports").textContent = (data.reports || []).length;
  setStatus(engine.status || "Ready", "success");
  const last = data.lastRun;
  byId("last-run").textContent = last
    ? `Completed ${last.completed_at} | Exceptions ${last.exceptions} | Records ${last.records_scanned} | ${last.report_path}`
    : "No audit execution recorded yet.";
}

function renderFiles(files) {
  byId("dataset-count").textContent = `${files.length} files`;
  const rows = files.map((item) => `
    <tr>
      <td>${esc(item.file_name)}</td>
      <td>${esc(item.month)}</td>
      <td><span class="badge neutral">${esc(item.type)}</span></td>
      <td>${formatBytes(item.size)}</td>
      <td>${esc(item.status)}</td>
      <td><span class="badge ${item.split_status === "Completed" ? "success" : "neutral"}">${esc(item.split_status)}</span></td>
    </tr>
  `).join("");
  byId("files-table").innerHTML = rows || emptyRow(6, "No datasets registered.");
}

function renderWorkspace(files) {
  const rows = files.map((item) => `
    <tr>
      <td>${esc(item.month)}</td>
      <td>${esc(item.workspace_path)}</td>
      <td>${esc((item.hash || "").slice(0, 18))}</td>
      <td>${esc(item.audit_status)}</td>
      <td>${esc(item.registered_at)}</td>
    </tr>
  `).join("");
  byId("workspace-table").innerHTML = rows || emptyRow(5, "Workspace registry is empty.");
}

function renderObservations(observations) {
  const rows = observations.map((obs) => `
    <tr>
      <td><input type="checkbox" checked></td>
      <td>${obs.code}</td>
      <td>${esc(obs.name)}</td>
      <td><span class="badge ${obs.risk.toLowerCase()}">${esc(obs.risk)}</span></td>
      <td>${esc(obs.status)}</td>
    </tr>
  `).join("");
  byId("observations-table").innerHTML = rows;
}

function renderReports(reports) {
  const newest = reports[0];
  byId("export-path").textContent = newest ? `Latest workbook: ${newest.path}` : "";
}

async function selectRawFiles() {
  const paths = await api.call("choose_raw_files");
  if (paths.length) {
    await api.call("register_files", paths);
    await refreshAll();
  }
}

async function selectSplitFolder() {
  const path = await api.call("choose_split_folder");
  if (path) {
    await api.call("register_split_folder", path);
    await refreshAll();
  }
}

async function splitPending() {
  byId("split-status").textContent = "Running";
  byId("split-log").innerHTML = [
    "Reading CSV...",
    "Detecting RECORD_TYPE sections...",
    "Creating chunks...",
    "Writing split datasets..."
  ].map((line) => `<li>${line}</li>`).join("");
  const result = await api.call("split_pending_files");
  byId("split-status").textContent = "Completed";
  byId("split-log").innerHTML += `<li>Completed. Files processed: ${result.processed}. Record types detected: ${result.recordTypes}.</li>`;
  await refreshAll();
}

async function runAudit() {
  const button = byId("run-audit-btn");
  button.disabled = true;
  showScreen("execution");
  const result = await api.call("run_audit", { mode: "all" });
  appendExecutionLog(result.message);
  startPolling();
}

function startPolling() {
  clearInterval(state.poller);
  state.poller = setInterval(async () => {
    const status = await api.call("get_execution_status");
    renderExecution(status);
    if (!status.running) {
      clearInterval(state.poller);
      byId("run-audit-btn").disabled = false;
      await refreshResults();
      await refreshAll();
    }
  }, 1000);
}

function renderExecution(status) {
  byId("execution-step").textContent = status.currentStep;
  byId("execution-progress").style.width = `${status.progress}%`;
  byId("exec-records").textContent = status.recordsScanned || 0;
  byId("exec-exceptions").textContent = status.exceptionsFound || 0;
  byId("exec-time").textContent = `${status.processingTime || 0}s`;
  byId("execution-log").textContent = (status.logs || []).join("\n") || "Running...";
}

function appendExecutionLog(line) {
  byId("execution-log").textContent = `${byId("execution-log").textContent}\n${line}`;
}

async function refreshResults() {
  const summary = await api.call("get_results_summary");
  byId("res-observations").textContent = summary.totalObservations || 34;
  byId("res-total").textContent = summary.totalExceptions || 0;
  byId("res-high").textContent = summary.high || 0;
  byId("res-medium").textContent = summary.medium || 0;
  byId("res-low").textContent = summary.low || 0;
  byId("export-path").textContent = summary.reportPath ? `Latest workbook: ${summary.reportPath}` : byId("export-path").textContent;

  const obs = await api.call("get_observation_summary");
  byId("observation-summary-table").innerHTML = obs.map((row) => `
    <tr>
      <td>${esc(row.Observation)}</td>
      <td>${esc(row.Obs_Label)}</td>
      <td><span class="badge ${String(row.Severity).toLowerCase()}">${esc(row.Severity)}</span></td>
      <td>${esc(row.Month)}</td>
      <td>${esc(row.Exception_Count)}</td>
    </tr>
  `).join("") || emptyRow(5, "No observation summary available.");
  await loadExceptions();
}

async function loadExceptions() {
  const filters = {
    Observation: byId("filter-observation").value,
    Branch_Code: byId("filter-branch").value,
    Borrower_Key: byId("filter-borrower").value,
    Month: byId("filter-month").value,
    Severity: byId("filter-severity").value
  };
  const rows = await api.call("get_exception_rows", filters);
  byId("exceptions-table").innerHTML = rows.map((row) => `
    <tr>
      <td>${esc(row.Observation)}</td>
      <td><span class="badge ${String(row.Severity).toLowerCase()}">${esc(row.Severity)}</span></td>
      <td>${esc(row.Record_Type)}</td>
      <td>${esc(row.Borrower_Key)}</td>
      <td>${esc(row.Branch_Code)}</td>
      <td>${esc(row.Loan_Account_No)}</td>
      <td>${esc(row.Month)}</td>
      <td class="detail">${esc(row.Detail)}</td>
    </tr>
  `).join("") || emptyRow(8, "No exceptions loaded.");
}

async function loadLogs() {
  const rows = await api.call("get_logs", byId("log-channel").value, byId("log-query").value);
  byId("app-logs").textContent = rows.map((row) => row.message).join("\n") || "No logs found.";
}

function byId(id) {
  return document.getElementById(id);
}

function setStatus(text, type) {
  const el = byId("engine-status");
  el.textContent = text;
  el.className = `badge ${type || "neutral"}`;
}

function formatBytes(value) {
  const bytes = Number(value || 0);
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
}

function emptyRow(cols, text) {
  return `<tr><td colspan="${cols}" class="empty">${text}</td></tr>`;
}

function esc(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}
