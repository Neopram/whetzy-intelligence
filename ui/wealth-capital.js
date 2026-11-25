/* W10 Founder Wealth + AQIL Mission Control. Owner-only UI; never stores personal payloads locally. */
(() => {
  const $ = (id) => document.getElementById(id);
  const esc = (value) => String(value ?? "").replace(/[&<>"']/g, (c) => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
  const ownerReady = () => typeof ownerToken !== "undefined" && Boolean(ownerToken);
  const setStatus = (id, message, error = false) => {
    const node = $(id); if (!node) return;
    node.textContent = message;
    node.classList.toggle("w10-error", Boolean(error));
  };
  const showJson = (id, value) => {
    const node = $(id); if (!node) return;
    node.textContent = JSON.stringify(value, null, 2);
  };
  const parsePayload = (id) => {
    const raw = $(id)?.value?.trim();
    if (!raw) throw new Error("Complete the JSON payload first.");
    try { return JSON.parse(raw); } catch { throw new Error("The JSON payload is invalid."); }
  };
  const post = (url, payload) => ownerRequest(url, {
    method: "POST",
    headers: {"Content-Type":"application/json"},
    body: JSON.stringify(payload)
  });
  const enableControls = () => {
    document.querySelectorAll("#wealth-capital-intelligence button").forEach((button) => {
      if (button.id !== "w10-personal-refresh" && button.id !== "w10-aqil-refresh" &&
          button.id !== "w10-risk-governance-refresh" && button.dataset.keepDisabled !== "true") {
        button.disabled = !ownerReady();
      }
    });
    ["w10-personal-refresh","w10-aqil-refresh","w10-risk-governance-refresh"].forEach((id) => {
      if ($(id)) $(id).disabled = !ownerReady();
    });
  };
  const renderSnapshotRows = (items) => {
    const root = $("w10-snapshot-list");
    if (!items.length) { root.innerHTML = '<div class="knowledge-empty">No personal snapshots recorded.</div>'; return; }
    root.innerHTML = items.map((x) => '<article class="knowledge-row"><strong>'+esc(x.snapshot_id)+'</strong>'+
      '<span>'+esc(x.currency)+' · source as-of '+esc(x.source_as_of)+'</span>'+
      '<span>SHA-256 · '+esc((x.source_sha256||"").slice(0,18))+'…</span>'+
      '<em>'+esc(x.status)+'</em></article>').join("");
  };
  async function refreshPersonal() {
    if (!ownerReady()) throw new Error("Connect the FGT Owner session first.");
    const data = await ownerRequest("/api/owner/wealth/snapshots");
    renderSnapshotRows(data.snapshots || []);
    setStatus("w10-personal-status", "FOUNDER_PERSONAL · Owner-only encrypted intake · raw source excluded from inventory · agent access denied.");
    $("w10-personal-state").textContent = "OWNER ONLY · "+(data.snapshots||[]).length+" SNAPSHOTS";
  }
  async function createSnapshot() {
    const payload = parsePayload("w10-snapshot-payload");
    const localDate = $("w10-snapshot-asof").value;
    if (!localDate) throw new Error("Enter the source as-of timestamp.");
    const result = await post("/api/owner/wealth/snapshots", {
      source_payload: payload,
      source_as_of: new Date(localDate).toISOString(),
      currency: $("w10-snapshot-currency").value.trim(),
      account_pseudonym: $("w10-snapshot-alias").value.trim(),
      retention_days: Number($("w10-snapshot-retention").value || 365)
    });
    $("w10-snapshot-payload").value = "";
    $("w10-snapshot-alias").value = "";
    showJson("w10-personal-analysis", result);
    setStatus("w10-personal-status", result.snapshot_created === false ?
      "Intake disabled: approved encryption provider unavailable. No plaintext fallback." :
      "Encrypted snapshot recorded · "+result.snapshot_id+" · agent access denied.");
    await refreshPersonal();
  }
  async function createReconciliation() {
    const result = await post("/api/owner/wealth/reconciliations", {
      snapshot_id: $("w10-reconcile-snapshot-id").value.trim(),
      records: parsePayload("w10-reconcile-records")
    });
    $("w10-reconcile-records").value = "";
    showJson("w10-personal-analysis", result);
    setStatus("w10-personal-status", "Reconciliation recorded · "+result.status+" · unknowns preserved.");
  }
  async function analyzeRisk() {
    const raw = $("w10-risk-scenarios").value.trim();
    const scenarios = raw ? JSON.parse(raw) : [];
    const result = await post("/api/owner/wealth/risk", {
      reconciliation_id: $("w10-risk-reconciliation-id").value.trim(),
      scenarios
    });
    showJson("w10-personal-analysis", result);
    setStatus("w10-personal-status", "Descriptive diagnostic only · ownership, valuation, tax and FX remain unverified/unassessed.");
  }
  async function refreshAQIL() {
    if (!ownerReady()) throw new Error("Connect the FGT Owner session first.");
    const urls = [
      "/api/owner/aqil/market-data/catalog",
      "/api/owner/aqil/experiments",
      "/api/owner/aqil/research-runs",
      "/api/owner/aqil/paper-portfolios",
      "/api/owner/aqil/risk-governance"
    ];
    const results = await Promise.allSettled(urls.map((url) => ownerRequest(url)));
    const [catalog, experiments, runs, paper, governance] = results.map((r) => r.status === "fulfilled" ? r.value : null);
    const providers = catalog?.providers || [];
    const datasets = catalog?.datasets || [];
    $("w10-aqil-providers").textContent = String(providers.filter((p) => p.enabled).length);
    $("w10-aqil-datasets").textContent = String(datasets.filter((d) => d.research_readiness === "RESEARCH_READY").length);
    $("w10-aqil-experiments").textContent = String((experiments?.experiments || []).length);
    $("w10-aqil-portfolios").textContent = String((paper?.portfolios || []).length);
    const output = {market_data_catalog:catalog,experiments,runs,paper_portfolios:paper,risk_governance:governance};
    showJson("w10-aqil-inventory", output);
    const failures = results.map((r,i) => r.status === "rejected" ? urls[i]+": "+r.reason.message : null).filter(Boolean);
    setStatus("w10-aqil-status", failures.length ?
      "Partial AQIL inventory · "+failures.join(" | ") :
      "AQIL research-only · providers disabled · rights unverified · datasets quarantined · run execution disabled · holdout not accessed · paper ledger only.");
    $("w10-aqil-state").textContent = (experiments?.experiments||[]).length+" EXPERIMENTS · PAPER ONLY";
  }
  function bindJsonAction(buttonId, payloadId, endpoint, label) {
    $(buttonId)?.addEventListener("click", async () => {
      try {
        const result = await post(endpoint, parsePayload(payloadId));
        showJson("w10-aqil-inventory", result);
        setStatus("w10-aqil-status", label+" · "+(result.status || result.research_readiness || "recorded"));
        await refreshAQIL();
      } catch (error) { setStatus("w10-aqil-status", error.message, true); }
    });
  }
  function bind() {
    enableControls();
    $("w10-personal-refresh")?.addEventListener("click", async () => {
      try { await refreshPersonal(); } catch (e) { setStatus("w10-personal-status",e.message,true); }
    });
    $("w10-snapshot-create")?.addEventListener("click", async () => {
      try { await createSnapshot(); } catch (e) { setStatus("w10-personal-status",e.message,true); }
    });
    $("w10-reconcile-create")?.addEventListener("click", async () => {
      try { await createReconciliation(); } catch (e) { setStatus("w10-personal-status",e.message,true); }
    });
    $("w10-risk-analyze")?.addEventListener("click", async () => {
      try { await analyzeRisk(); } catch (e) { setStatus("w10-personal-status",e.message,true); }
    });
    $("w10-aqil-refresh")?.addEventListener("click", async () => {
      try { await refreshAQIL(); } catch (e) { setStatus("w10-aqil-status",e.message,true); }
    });
    $("w10-risk-governance-refresh")?.addEventListener("click", async () => {
      try {
        const data = await ownerRequest("/api/owner/aqil/risk-governance");
        showJson("w10-aqil-inventory",data);
        setStatus("w10-aqil-status","Risk governance loaded · internal reviews only · external clearance not provided.");
      } catch(e) { setStatus("w10-aqil-status",e.message,true); }
    });
    bindJsonAction("w10-provider-create","w10-provider-payload","/api/owner/aqil/market-data/providers","Provider evidence recorded");
    bindJsonAction("w10-instrument-create","w10-instrument-payload","/api/owner/aqil/market-data/instruments","Instrument metadata recorded");
    bindJsonAction("w10-dataset-create","w10-dataset-payload","/api/owner/aqil/market-data/datasets","Dataset manifest recorded");
    bindJsonAction("w10-experiment-create","w10-experiment-payload","/api/owner/aqil/experiments","Experiment preregistered");
    bindJsonAction("w10-run-create","w10-run-payload","/api/owner/aqil/research-runs","Run plan recorded");
    bindJsonAction("w10-paper-create","w10-paper-create-payload","/api/owner/aqil/paper-portfolios/create","Paper portfolio created");
    bindJsonAction("w10-paper-market-create","w10-paper-market-payload","/api/owner/aqil/paper-portfolios/market-snapshots","Unverified paper snapshot recorded");
    bindJsonAction("w10-paper-order-create","w10-paper-order-payload","/api/owner/aqil/paper-portfolios/simulate-order","Paper order simulated");
    bindJsonAction("w10-owner-decision-create","w10-owner-decision-payload","/api/owner/aqil/risk-decisions","FGT decision recorded");
  }
  window.refreshWealthCapital = async () => {
    enableControls();
    if (!ownerReady()) return;
    const results = await Promise.allSettled([refreshPersonal(),refreshAQIL()]);
    const errors = results.filter((x) => x.status === "rejected");
    if (errors.length) setStatus("w10-aqil-status","Workspace loaded partially · "+errors.map(x=>x.reason.message).join(" | "),true);
  };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded",bind,{once:true});
  else bind();
})();
