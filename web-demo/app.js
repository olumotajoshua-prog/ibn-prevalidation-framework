"use strict";

const scenarios = [
  { id: "TC-01", title: "Guest to Finance is rejected", rule: "GR-02", intent: { source: "Guest", destination: "Finance", service: "80", action: "ALLOW" }, policies: [], expected: "REJECTED" },
  { id: "TC-02", title: "Duplicate IT-to-Cloud policy is rejected", rule: "GR-06", intent: { source: "IT", destination: "Cloud", service: "8080", action: "ALLOW" }, policies: [{ intent_id: "ACTIVE-02", source: "IT", destination: "Cloud", service: "8080", action: "ALLOW" }], expected: "REJECTED" },
  { id: "TC-03", title: "Contradictory policy is rejected", rule: "GR-05", intent: { source: "IT", destination: "Cloud", service: "8080", action: "DENY" }, policies: [{ intent_id: "ACTIVE-03", source: "IT", destination: "Cloud", service: "8080", action: "ALLOW" }], expected: "REJECTED" },
  { id: "TC-04", title: "Compliant IT-to-Cloud request is accepted", rule: "ALL", intent: { source: "IT", destination: "Cloud", service: "8080", action: "ALLOW" }, policies: [], expected: "ACCEPTED" },
  { id: "TC-05", title: "Blanket Finance access is rejected", rule: "GR-03", intent: { source: "IT", destination: "Finance", service: "all", action: "ALLOW" }, policies: [], expected: "REJECTED" },
  { id: "TC-06", title: "Guest-to-Cloud access is rejected", rule: "GR-04", intent: { source: "Guest", destination: "Cloud", service: "443", action: "ALLOW" }, policies: [], expected: "REJECTED" },
  { id: "TC-07", title: "Specific policy shadowed by broader policy is flagged", rule: "GR-07", intent: { source: "IT", destination: "Cloud", service: "443", action: "ALLOW" }, policies: [{ intent_id: "ACTIVE-07", source: "IT", destination: "Cloud", service: "all", action: "ALLOW", priority: 200 }], expected: "FLAGGED_SHADOWED" },
  { id: "TC-08", title: "Guest request receives a default 24-hour expiry", rule: "GR-10", intent: { source: "Guest", destination: "IT", service: "80", action: "ALLOW", temporary: true }, policies: [], expected: "ACCEPTED" }
];

const rules = [
  ["GR-01", "Default Deny", "Reject missing fields, invalid actions and invalid ports."],
  ["GR-02", "Guest Isolation", "Deny Guest access to protected destinations."],
  ["GR-03", "Finance Restriction", "Reject blanket ALLOW access to Finance."],
  ["GR-04", "Controlled Cloud", "Allow Cloud access only from IT or Finance."],
  ["GR-05", "Contradiction", "Reject the opposite action for an active tuple."],
  ["GR-06", "Duplicate", "Reject an identical active policy."],
  ["GR-07", "Shadowing", "Flag a policy covered by a broader active rule."],
  ["GR-08", "Audit Logging", "Record every validation decision and accepted intent."],
  ["GR-09", "Atomic Transition", "Install and verify new policy before removing old."],
  ["GR-10", "Bounded Access", "Add a 24-hour expiry to temporary or Guest access."]
];

const subnet = { finance: "10.0.1.0/24", it: "10.0.2.0/24", guest: "10.0.3.0/24", cloud: "10.0.4.0/24" };
const knownSegments = { it: "IT", guest: "Guest", finance: "Finance", cloud: "Cloud" };
const broadServices = new Set(["all", "*", "any"]);

const $ = (id) => document.getElementById(id);
const form = $("intent-form");
const scenarioSelect = $("scenario");

function normalizeSegment(value) {
  const cleaned = String(value || "").trim();
  return knownSegments[cleaned.toLowerCase()] || cleaned.replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function normalizedIntent(input) {
  return {
    source: normalizeSegment(input.source),
    destination: normalizeSegment(input.destination),
    service: String(input.service || "").trim().toLowerCase(),
    action: String(input.action || "").trim().toUpperCase(),
    priority: Number.isFinite(Number(input.priority)) ? Number(input.priority) : 100,
    temporary: Boolean(input.temporary),
    expiry: input.expiry || null,
    audit_required: false
  };
}

function reject(intent, rule, reason) {
  return { status: "REJECTED", reason, intent, triggered_rules: [rule], warnings: [], deployable: false };
}

function validate(rawIntent, activePolicies = []) {
  const intent = normalizedIntent(rawIntent);
  const policies = activePolicies.map(normalizedIntent);

  const missing = ["source", "destination", "service", "action"].filter((field) => !intent[field]);
  if (missing.length) return reject(intent, "GR-01", `Missing required field(s): ${missing.join(", ")}`);
  if (!new Set(["ALLOW", "DENY"]).has(intent.action)) return reject(intent, "GR-01", "Action must be ALLOW or DENY");
  if (!broadServices.has(intent.service) && (!/^\d+$/.test(intent.service) || Number(intent.service) < 1 || Number(intent.service) > 65535)) {
    return reject(intent, "GR-01", "Service must be all/*/any or a TCP port from 1 to 65535");
  }
  if (intent.action === "ALLOW" && intent.source.toLowerCase() === "guest" && intent.destination.toLowerCase() === "finance") {
    return reject(intent, "GR-02", "Guest cannot access Finance");
  }
  if (intent.action === "ALLOW" && intent.destination.toLowerCase() === "finance" && broadServices.has(intent.service)) {
    return reject(intent, "GR-03", "Blanket access to Finance is not permitted");
  }
  if (intent.action === "ALLOW" && intent.destination.toLowerCase() === "cloud" && !new Set(["it", "finance"]).has(intent.source.toLowerCase())) {
    return reject(intent, "GR-04", "Only IT or Finance may access Cloud");
  }

  for (const policy of policies) {
    const sameTuple = policy.source.toLowerCase() === intent.source.toLowerCase() && policy.destination.toLowerCase() === intent.destination.toLowerCase() && policy.service === intent.service;
    if (!sameTuple) continue;
    if (policy.action !== intent.action) return reject(intent, "GR-05", "Contradictory policy detected");
    return reject(intent, "GR-06", "Duplicate policy detected");
  }

  for (let index = 0; index < policies.length; index += 1) {
    const policy = policies[index];
    const samePath = policy.source.toLowerCase() === intent.source.toLowerCase() && policy.destination.toLowerCase() === intent.destination.toLowerCase();
    if (samePath && broadServices.has(policy.service) && !broadServices.has(intent.service)) {
      return {
        status: "FLAGGED_SHADOWED",
        reason: `Shadowed by broader active policy ${activePolicies[index].intent_id || "ACTIVE"}`,
        intent,
        triggered_rules: ["GR-07"],
        warnings: ["Administrator review is required before deployment"],
        deployable: false
      };
    }
  }

  const triggered = ["GR-08"];
  const reasons = [];
  intent.audit_required = true;
  if ((intent.source.toLowerCase() === "guest" || intent.temporary) && !intent.expiry) {
    intent.expiry = new Date(Date.now() + 24 * 60 * 60 * 1000).toISOString();
    triggered.push("GR-10");
    reasons.push("default 24-hour expiry applied");
  }
  return {
    status: "ACCEPTED",
    reason: `Intent passed all enabled Golden Rules${reasons.length ? `; ${reasons.join("; ")}` : ""}`,
    intent,
    triggered_rules: triggered,
    warnings: [],
    deployable: true
  };
}

function intentToFlow(intent) {
  const fields = [`priority=${intent.priority}`];
  const specificPort = !broadServices.has(intent.service);
  fields.push(specificPort ? "tcp" : "ip");
  if (subnet[intent.source.toLowerCase()]) fields.push(`nw_src=${subnet[intent.source.toLowerCase()]}`);
  if (subnet[intent.destination.toLowerCase()]) fields.push(`nw_dst=${subnet[intent.destination.toLowerCase()]}`);
  if (specificPort) fields.push(`tp_dst=${intent.service}`);
  fields.push(`actions=${intent.action === "ALLOW" ? "NORMAL" : "drop"}`);
  return fields.join(",");
}

function currentIntent() {
  return {
    source: $("source").value,
    destination: $("destination").value,
    service: $("service").value,
    action: $("action").value,
    temporary: $("temporary").checked,
    priority: 100
  };
}

function selectedPolicies() {
  const scenario = scenarios.find((item) => item.id === scenarioSelect.value);
  return scenario ? scenario.policies : [];
}

function loadScenario(id) {
  const scenario = scenarios.find((item) => item.id === id);
  if (!scenario) return;
  $("source").value = scenario.intent.source;
  $("destination").value = scenario.intent.destination;
  $("service").value = scenario.intent.service;
  $("action").value = scenario.intent.action;
  $("temporary").checked = Boolean(scenario.intent.temporary);
}

function setStatusClass(element, status) {
  element.className = `decision-badge ${status === "ACCEPTED" ? "accepted" : status === "REJECTED" ? "rejected" : "flagged"}`;
}

function renderDecision(decision) {
  const badge = $("decision-badge");
  badge.textContent = decision.status;
  setStatusClass(badge, decision.status);

  const style = decision.status === "ACCEPTED"
    ? { icon: "✓", color: "var(--green)", title: "Intent accepted" }
    : decision.status === "REJECTED"
      ? { icon: "×", color: "var(--red)", title: "Intent rejected" }
      : { icon: "!", color: "var(--amber)", title: "Administrator review required" };
  const icon = $("decision-icon");
  icon.textContent = style.icon;
  icon.style.color = style.color;
  icon.style.borderColor = `color-mix(in srgb, ${style.color} 30%, transparent)`;
  icon.style.background = `color-mix(in srgb, ${style.color} 10%, transparent)`;
  $("decision-label").textContent = style.title;
  $("decision-reason").textContent = decision.reason;
  $("rules-output").textContent = decision.triggered_rules.join(", ") || "None";
  $("gate-output").textContent = decision.deployable ? "OPEN · dry run" : "BLOCKED";
  $("audit-output").textContent = "RECORDED";

  $("intent-output").textContent = JSON.stringify(decision.intent, null, 2);
  $("flow-output").textContent = decision.deployable
    ? `# OpenFlow 1.3 dry-run expression\n${intentToFlow(decision.intent)}\n\n# Validated policy recorded; no switch changed.`
    : `# No flow generated\n# Deployment blocked because status is ${decision.status}.`;
  const audit = {
    timestamp: new Date().toISOString(),
    event: "INTENT_VALIDATED",
    status: decision.status,
    reason: decision.reason,
    triggered_rules: decision.triggered_rules,
    deployable: decision.deployable
  };
  $("audit-log").textContent = JSON.stringify(audit, null, 2);

  document.querySelectorAll(".pipeline-step").forEach((step) => step.classList.add("active"));
}

scenarioSelect.addEventListener("change", () => {
  if (scenarioSelect.value !== "custom") loadScenario(scenarioSelect.value);
});

["source", "destination", "service", "action", "temporary"].forEach((id) => {
  $(id).addEventListener("input", () => { scenarioSelect.value = "custom"; });
});

form.addEventListener("submit", (event) => {
  event.preventDefault();
  renderDecision(validate(currentIntent(), selectedPolicies()));
});

document.querySelectorAll(".tab").forEach((tab) => {
  tab.addEventListener("click", () => {
    document.querySelectorAll(".tab").forEach((item) => { item.classList.remove("active"); item.setAttribute("aria-selected", "false"); });
    document.querySelectorAll(".tab-panel").forEach((item) => item.classList.remove("active"));
    tab.classList.add("active");
    tab.setAttribute("aria-selected", "true");
    $(tab.dataset.tab).classList.add("active");
  });
});

$("run-all").addEventListener("click", () => {
  const body = $("scenario-table-body");
  body.textContent = "";
  let passed = 0;
  scenarios.forEach((scenario) => {
    const decision = validate(scenario.intent, scenario.policies);
    const pass = decision.status === scenario.expected;
    if (pass) passed += 1;
    const row = document.createElement("tr");
    row.innerHTML = `<td><strong>${scenario.id}</strong></td><td>${scenario.rule}</td><td>${scenario.expected}</td><td>${decision.status}</td><td class="result-pass">${pass ? "PASS" : "FAIL"}</td>`;
    body.appendChild(row);
  });
  $("scenario-score").textContent = `${passed}/8 passed`;
  $("scenario-results").hidden = false;
  $("scenario-results").scrollIntoView({ behavior: "smooth", block: "nearest" });
});

const rulesGrid = $("rules-grid");
rules.forEach(([id, name, description]) => {
  const card = document.createElement("article");
  card.className = "rule-card";
  card.innerHTML = `<span>${id}</span><h3>${name}</h3><p>${description}</p>`;
  rulesGrid.appendChild(card);
});

loadScenario("TC-04");
