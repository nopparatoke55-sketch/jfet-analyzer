/* Lab 06 — FET Bias & Q-Point Analyzer (vanilla JS, no external libraries) */

const state = {
  cases: [],
  currentId: null,
  paramsByCase: {},
  seq: 0,
  timer: null,
};

const STATUS_CLASS = {
  SATURATION: "sat",
  CUTOFF: "cutoff",
  WARNING: "warn",
  INPUT_INVALID: "err",
  NO_PHYSICAL_ROOT: "err",
};

function esc(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function isNum(value) {
  return typeof value === "number" && Number.isFinite(value);
}

function fmtNum(value) {
  if (isNum(value)) {
    if (Number.isInteger(value)) return String(value);
    return String(Number(value.toFixed(3)));
  }
  return String(value ?? "?");
}

function fmt3(value) {
  return isNum(value) ? value.toFixed(3) : "—";
}

async function getJSON(url) {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`HTTP ${response.status}`);
  return response.json();
}

async function postJSON(url, body) {
  const response = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!response.ok && response.status !== 400) {
    throw new Error(`HTTP ${response.status}`);
  }
  return response.json();
}

function currentCase() {
  return state.cases.find((item) => item.id === state.currentId);
}

function currentParams() {
  const c = currentCase();
  const stored = state.paramsByCase[state.currentId];
  return stored || { ...c.params };
}

/* ----------------------------- initialisation ----------------------------- */

async function init() {
  const select = document.getElementById("caseSelect");
  const resetBtn = document.getElementById("resetBtn");
  try {
    const data = await getJSON("/api/cases");
    state.cases = data.cases;
  } catch (error) {
    document.getElementById("errorBox").hidden = false;
    document.getElementById("errorBox").textContent =
      "โหลดรายการกรณีศึกษาไม่ได้: " + error.message;
    return;
  }
  const groups = new Map();
  for (const c of state.cases) {
    const groupLabel = c.device_label || c.device;
    if (!groups.has(groupLabel)) {
      const group = document.createElement("optgroup");
      group.label = groupLabel;
      groups.set(groupLabel, group);
      select.appendChild(group);
    }
    const opt = document.createElement("option");
    opt.value = c.id;
    opt.textContent = `${c.id} · ${c.bias_label || c.bias}`;
    groups.get(groupLabel).appendChild(opt);
  }
  const query = new URLSearchParams(window.location.search);
  const requested = query.get("case");
  const initial =
    state.cases.find((c) => c.id === requested) ||
    state.cases.find((c) => c.id === "EE02") ||
    state.cases[0];
  state.currentId = initial.id;
  select.value = initial.id;

  // Optional deep-link parameter overrides, e.g. ?case=EE07&vg=1
  const params = { ...initial.params };
  for (const [key, value] of query.entries()) {
    if (initial.fields.some((f) => f.name === key)) {
      const parsed = Number(value);
      if (Number.isFinite(parsed)) params[key] = parsed;
    }
  }
  state.paramsByCase[initial.id] = params;

  select.addEventListener("change", () => {
    state.currentId = select.value;
    history.replaceState(null, "", `?case=${encodeURIComponent(state.currentId)}`);
    renderCase();
    analyze();
  });
  resetBtn.addEventListener("click", () => {
    const c = currentCase();
    state.paramsByCase[c.id] = { ...c.params };
    renderCase();
    analyze();
  });
  renderCase();
  analyze();
}

function renderCase() {
  const c = currentCase();
  const params = currentParams();
  document.getElementById("caseBadges").innerHTML =
    `<span class="badge">${esc(c.device_label || c.device)}</span>` +
    `<span class="badge bias">${esc(c.bias_label || c.bias)}</span>`;
  document.getElementById("caseNote").textContent = c.note || "";
  renderFields(c, params);
  renderSchematic(c, params);
}

function renderFields(c, params) {
  const form = document.getElementById("paramForm");
  form.innerHTML = c.fields
    .map((f) => {
      const value = params[f.name];
      const safeValue = esc(value);
      return `
      <label class="param-field">
        <span class="plabel"><span>${esc(f.label)}</span><span class="unit">${esc(f.unit)}</span></span>
        <input type="number" name="${esc(f.name)}" value="${safeValue}"
               step="${f.step}" min="${f.min}" max="${f.max}" inputmode="decimal">
      </label>`;
    })
    .join("");

  form.querySelectorAll("input").forEach((input) => {
    input.addEventListener("input", (event) => {
      const raw = event.target.value;
      const parsed = Number(raw);
      const cNow = currentCase();
      if (!state.paramsByCase[cNow.id]) state.paramsByCase[cNow.id] = { ...cNow.params };
      if (raw !== "" && Number.isFinite(parsed)) {
        state.paramsByCase[cNow.id][input.name] = parsed;
        input.classList.remove("invalid");
      } else {
        state.paramsByCase[cNow.id][input.name] = raw;
      }
      renderSchematic(cNow, state.paramsByCase[cNow.id]);
      scheduleAnalyze();
    });
  });
}

function scheduleAnalyze() {
  clearTimeout(state.timer);
  state.timer = setTimeout(analyze, 140);
}

/* ------------------------------ schematic SVG ----------------------------- */

function groundSvg(x, y) {
  return (
    `<path d="M${x - 11} ${y}H${x + 11}"/>` +
    `<path d="M${x - 7} ${y + 5}H${x + 7}"/>` +
    `<path d="M${x - 3} ${y + 10}H${x + 3}"/>`
  );
}

function schematicSvg(c, params) {
  const val = (key) => {
    const v = params[key];
    return isNum(v) ? fmtNum(v) : String(v ?? "?");
  };
  const device = c.device;
  const bias = c.bias;
  const S = "#395f75";
  const labels = [];
  const out = [];
  const add = (txt) => out.push(txt);

  add(`<svg viewBox="0 0 460 330" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Bias schematic">`);
  add(`<rect width="460" height="330" fill="#f7fafc"/>`);
  add(`<g fill="none" stroke="${S}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round">`);

  // VDD rail + RD
  if (bias === "divider") add(`<path d="M120 40H270"/>`);
  add(`<path d="M270 40V60"/>`);
  add(`<rect x="259" y="60" width="22" height="48" fill="#fff"/>`);
  add(`<path d="M270 108V143"/>`);

  // Source path
  if (bias === "self" || bias === "divider") {
    add(`<path d="M270 197V214"/>`);
    add(`<rect x="259" y="214" width="22" height="46" fill="#fff"/>`);
    add(`<path d="M270 260V292"/>`);
  } else {
    add(`<path d="M270 197V292"/>`);
  }

  // Gate branch
  if (bias === "fixed") {
    add(`<path d="M120 170V196"/>`);
    add(`<circle cx="120" cy="210" r="14" fill="#fff"/>`);
    add(`<path d="M120 224V264"/>`);
  } else if (bias === "self") {
    add(`<path d="M120 170V182"/>`);
    add(`<rect x="109" y="182" width="22" height="44" fill="#fff"/>`);
    add(`<path d="M120 226V258"/>`);
  } else if (bias === "divider") {
    add(`<path d="M120 40V62"/>`);
    add(`<rect x="109" y="62" width="22" height="44" fill="#fff"/>`);
    add(`<path d="M120 106V190"/>`);
    add(`<rect x="109" y="190" width="22" height="44" fill="#fff"/>`);
    add(`<path d="M120 234V268"/>`);
  } else {
    // Drain-to-gate feedback
    add(`<path d="M120 170V118H158"/>`);
    add(`<rect x="158" y="107" width="50" height="22" fill="#fff"/>`);
    add(`<path d="M208 118H270"/>`);
  }

  // Gate wire + gate plate
  if (device === "JFET") {
    add(`<path d="M120 170H250"/>`);
  } else {
    add(`<path d="M120 170H248"/>`);
    add(`<path d="M248 150V190"/>`);
  }

  // Channel
  if (device === "e-MOSFET") {
    add(`<path d="M270 143V158M270 163V178M270 183V198" stroke-width="4"/>`);
  } else {
    add(`<path d="M270 143V198" stroke-width="4"/>`);
  }

  // N-channel arrow
  if (device === "JFET") {
    add(`<polygon points="266,170 250,162 250,178" fill="${S}" stroke="none"/>`);
  } else {
    add(`<path d="M270 170H294V198H270"/>`);
    add(`<polygon points="272,170 286,163 286,177" fill="${S}" stroke="none"/>`);
  }

  // Grounds
  add(groundSvg(270, 292));
  if (bias === "fixed") add(groundSvg(120, 264));
  if (bias === "self") add(groundSvg(120, 258));
  if (bias === "divider") add(groundSvg(120, 268));
  add(`</g>`);

  // Junction dots
  if (bias === "feedback") {
    add(`<circle cx="270" cy="118" r="3.4" fill="${S}"/>`);
  }
  if (bias === "divider" || bias === "feedback") {
    add(`<circle cx="120" cy="170" r="3.4" fill="${S}"/>`);
  }

  // Labels
  const t = (x, y, txt, opts = {}) => {
    const size = opts.size || 12;
    const weight = opts.weight || 600;
    const anchor = opts.anchor || "start";
    const fill = opts.fill || "#17344b";
    labels.push(
      `<text x="${x}" y="${y}" font-size="${size}" font-weight="${weight}" ` +
        `text-anchor="${anchor}" fill="${fill}">${esc(txt)}</text>`
    );
  };

  t(282, 35, `+VDD = ${val("vdd")} V`, { size: 12.5, weight: 700 });
  t(289, 90, `RD = ${val("rd")} kΩ`);
  if (bias === "self" || bias === "divider") {
    t(289, 242, `RS = ${val("rs")} kΩ`);
  }
  if (bias === "fixed") {
    t(120, 152, `VG = ${val("vg")} V`, { anchor: "middle", weight: 700 });
    labels.push(`<text x="120" y="206" font-size="12" font-weight="700" text-anchor="middle" fill="#17344b">+</text>`);
    labels.push(`<text x="120" y="222" font-size="14" font-weight="700" text-anchor="middle" fill="#17344b">−</text>`);
  } else if (bias === "self") {
    t(134, 200, "RG", { weight: 700 });
    t(134, 214, "IG ≈ 0", { size: 10.5, weight: 500, fill: "#486275" });
  } else if (bias === "divider") {
    t(136, 78, `R1 = ${val("r1")} kΩ`);
    t(136, 210, `R2 = ${val("r2")} kΩ`);
  } else {
    t(183, 100, "RG (IG ≈ 0)", { anchor: "middle", size: 11, weight: 700 });
  }
  t(232, 157, "G", { size: 11, weight: 700, fill: "#486275" });
  t(279, 139, "D", { size: 11, weight: 700, fill: "#486275" });
  t(279, 194, "S", { size: 11, weight: 700, fill: "#486275" });
  const devShort =
    device === "JFET" ? "N-channel JFET" : device === "d-MOSFET" ? "N-channel d-MOSFET" : "N-channel e-MOSFET";
  t(302, 132, "Q1", { size: 11.5, weight: 800 });
  t(302, 146, devShort, { size: 10.5, weight: 600, fill: "#486275" });

  add(labels.join(""));
  add(`</svg>`);
  return out.join("");
}

function renderSchematic(c, params) {
  const box = document.getElementById("schematic");
  try {
    box.innerHTML = schematicSvg(c, params);
  } catch (error) {
    box.innerHTML = `<p class="hint">วาดวงจรไม่สำเร็จ: ${esc(error.message)}</p>`;
  }
}

/* --------------------------------- charts --------------------------------- */

function niceStep(range, target) {
  const raw = range / Math.max(2, target);
  const mag = Math.pow(10, Math.floor(Math.log10(raw)));
  const norm = raw / mag;
  let mult;
  if (norm <= 1) mult = 1;
  else if (norm <= 2) mult = 2;
  else if (norm <= 5) mult = 5;
  else mult = 10;
  return mult * mag;
}

function makeTicks(min, max, target = 6) {
  const span = max - min;
  if (!(span > 0)) return [];
  const step = niceStep(span, target);
  const decimals = Math.max(0, Math.min(4, Math.ceil(-Math.log10(step) - 1e-9)));
  const start = Math.ceil(min / step - 1e-9) * step;
  const ticks = [];
  for (let t = start; t <= max + step * 1e-6; t += step) {
    const value = Math.abs(t) < step * 1e-9 ? 0 : t;
    ticks.push({ v: value, label: value.toFixed(decimals) });
    if (ticks.length > 60) break;
  }
  return ticks;
}

function renderLegend(containerId, items) {
  const box = document.getElementById(containerId);
  box.innerHTML = items
    .map(
      (item) =>
        `<span><i style="border-top-color:${item.color};border-top-style:${item.dashed ? "dashed" : "solid"}"></i>${esc(item.label)}</span>`
    )
    .join("");
}

function drawChart(container, graph, kind, status) {
  if (!graph) {
    container.innerHTML = `<p class="hint">ไม่มีข้อมูลกราฟสำหรับค่าที่ป้อน</p>`;
    return;
  }
  const W = 580;
  const H = 410;
  const m = { l: 68, r: 24, t: 28, b: 62 };
  const pw = W - m.l - m.r;
  const ph = H - m.t - m.b;
  const x0 = graph.xlim[0];
  const x1 = graph.xlim[1];
  const y0 = graph.ylim[0];
  const y1 = graph.ylim[1];
  const X = (v) => m.l + ((v - x0) / (x1 - x0)) * pw;
  const Y = (v) => m.t + ((y1 - v) / (y1 - y0)) * ph;
  const uid = `clip-${kind}`;
  const parts = [];

  parts.push(`<svg viewBox="0 0 ${W} ${H}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="${kind} chart">`);
  parts.push(`<defs><clipPath id="${uid}"><rect x="${m.l}" y="${m.t}" width="${pw}" height="${ph}"/></clipPath></defs>`);
  parts.push(`<rect x="${m.l}" y="${m.t}" width="${pw}" height="${ph}" fill="#ffffff"/>`);

  if (graph.shade_from_x !== undefined && graph.shade_from_x !== null && graph.shade_from_x < x1) {
    const sx = Math.max(m.l, X(graph.shade_from_x));
    parts.push(`<rect x="${sx}" y="${m.t}" width="${m.l + pw - sx}" height="${ph}" fill="#fdeceb" opacity="0.8"/>`);
    parts.push(
      `<text x="${m.l + pw - 8}" y="${m.t + 17}" text-anchor="end" font-size="11" fill="#a44a3a">${esc(graph.shade_label || "")}</text>`
    );
  }

  const xticks = makeTicks(x0, x1, 6);
  const yticks = makeTicks(y0, y1, 5);
  for (const tick of yticks) {
    const y = Y(tick.v);
    parts.push(`<line x1="${m.l}" y1="${y}" x2="${m.l + pw}" y2="${y}" stroke="#e1ebf0" stroke-width="1"/>`);
    parts.push(`<text x="${m.l - 8}" y="${y + 4}" text-anchor="end" font-size="11" fill="#486275">${tick.label}</text>`);
  }
  for (const tick of xticks) {
    const x = X(tick.v);
    parts.push(`<line x1="${x}" y1="${m.t}" x2="${x}" y2="${m.t + ph}" stroke="#e1ebf0" stroke-width="1"/>`);
    parts.push(`<text x="${x}" y="${m.t + ph + 17}" text-anchor="middle" font-size="11" fill="#486275">${tick.label}</text>`);
  }
  parts.push(`<rect x="${m.l}" y="${m.t}" width="${pw}" height="${ph}" fill="none" stroke="#9fb6c4" stroke-width="1.2"/>`);

  const polyline = (points, attrs) => {
    const pts = points.map(([x, y]) => `${X(x).toFixed(2)},${Y(y).toFixed(2)}`).join(" ");
    parts.push(`<polyline points="${pts}" fill="none" clip-path="url(#${uid})" ${attrs}/>`);
  };

  if (kind === "transfer") {
    polyline(graph.xs.map((x, i) => [x, graph.ys[i]]),
      `stroke="#07766e" stroke-width="2.8" stroke-linejoin="round"`);
    polyline(graph.bias_line, `stroke="#a65a2c" stroke-width="2.2" stroke-dasharray="7 5"`);
  } else {
    polyline(graph.line, `stroke="#2f5f8f" stroke-width="2.8" stroke-linejoin="round"`);
  }

  const q = graph.q;
  if (q && isNum(q.x) && isNum(q.y)) {
    const qx = X(q.x);
    const qy = Y(q.y);
    const qColor = status === "SATURATION" || status === "CUTOFF" ? "#103658" : "#b23a2b";
    parts.push(`<g clip-path="url(#${uid})">`);
    parts.push(`<line x1="${m.l}" y1="${qy}" x2="${qx}" y2="${qy}" stroke="#8fa3b0" stroke-width="1.3" stroke-dasharray="4 4"/>`);
    parts.push(`<line x1="${qx}" y1="${m.t + ph}" x2="${qx}" y2="${qy}" stroke="#8fa3b0" stroke-width="1.3" stroke-dasharray="4 4"/>`);
    parts.push(`</g>`);
    parts.push(`<circle cx="${qx}" cy="${qy}" r="5.6" fill="${qColor}" stroke="#ffffff" stroke-width="2"/>`);
    const nearRight = q.x > x0 + 0.72 * (x1 - x0);
    const nearTop = q.y > y0 + 0.82 * (y1 - y0);
    const lx = qx + (nearRight ? -11 : 11);
    const ly = qy + (nearTop ? 20 : -11);
    const anchor = nearRight ? "end" : "start";
    parts.push(
      `<text x="${lx}" y="${ly}" text-anchor="${anchor}" font-size="12.5" font-weight="800" ` +
        `fill="${qColor}" paint-order="stroke" stroke="#ffffff" stroke-width="3">` +
        `${esc(`Q (${fmtNum(q.x)}, ${fmtNum(q.y)})`)}</text>`
    );
  }

  // Axis titles
  parts.push(
    `<text x="${m.l + pw / 2}" y="${H - 16}" text-anchor="middle" font-size="13" font-weight="700" fill="#17344b">${esc(graph.xlabel)}</text>`
  );
  parts.push(
    `<text transform="rotate(-90 16 ${m.t + ph / 2})" x="16" y="${m.t + ph / 2}" text-anchor="middle" font-size="13" font-weight="700" fill="#17344b">${esc(graph.ylabel)}</text>`
  );
  parts.push(`</svg>`);
  container.innerHTML = parts.join("");
}

/* ------------------------------- result view ------------------------------ */

function metric(label, value, unit, extraClass = "") {
  const unitHtml = unit ? `<small>${esc(unit)}</small>` : "";
  return (
    `<div class="metric ${extraClass}">` +
    `<span class="mlabel">${esc(label)}</span>` +
    `<span class="mvalue">${esc(value)}${unitHtml}</span>` +
    `</div>`
  );
}

function renderResult(result) {
  const badge = document.getElementById("statusBadge");
  const errorBox = document.getElementById("errorBox");
  const qGrid = document.getElementById("qGrid");
  const stepsBox = document.getElementById("stepsBox");
  const stepsList = document.getElementById("stepsList");
  const msg = document.getElementById("resultMessage");
  const transferChart = document.getElementById("transferChart");
  const loadChart = document.getElementById("loadChart");

  const status = result.status || "INPUT_INVALID";
  badge.textContent = status;
  badge.className = "status " + (STATUS_CLASS[status] || "err");

  if (status === "INPUT_INVALID" || (result.errors && result.errors.length)) {
    const list = (result.errors || [result.message || "Invalid input"]).map((e) => `<li>${esc(e)}</li>`).join("");
    errorBox.hidden = false;
    errorBox.innerHTML = `<strong>Input ไม่ถูกต้อง — ยังไม่คำนวณ Q-point</strong><ul>${list}</ul>`;
    qGrid.innerHTML = "";
    stepsBox.hidden = true;
    stepsList.innerHTML = "";
    msg.className = "result-message error";
    msg.textContent = result.message || "Invalid input.";
    renderLegend("transferLegend", []);
    renderLegend("loadLegend", []);
    transferChart.innerHTML = `<p class="hint">ไม่สามารถวาดกราฟได้จนกว่าค่าที่ป้อนจะถูกต้อง</p>`;
    loadChart.innerHTML = `<p class="hint">ไม่สามารถวาดกราฟได้จนกว่าค่าที่ป้อนจะถูกต้อง</p>`;
    return;
  }

  errorBox.hidden = true;
  errorBox.innerHTML = "";

  const v = result.values || {};
  const isEnh = result.device === "e-MOSFET";
  const limitTitle = isEnh ? "VGS − VT" : "VGS − VP";

  qGrid.innerHTML = [
    metric("IDQ", fmt3(v.idq_ma), "mA"),
    metric("VGSQ", fmt3(v.vgsq_v), "V"),
    metric("VDSQ", fmt3(v.vdsq_v), "V"),
    metric("VG", fmt3(v.vg_v), "V"),
    metric("VS", fmt3(v.vs_v), "V"),
    metric("VD", fmt3(v.vd_v), "V"),
    metric("Device", result.device_label || result.device, "", "status-metric"),
    metric("Bias method", result.bias_label || result.bias, "", "status-metric"),
    metric(limitTitle, fmt3(v.vgs_limit_v), "V"),
    metric("Operating region", `${status} · ${result.region || ""}`, "", "status-metric full"),
  ].join("");

  stepsBox.hidden = false;
  stepsList.innerHTML = (result.steps || [])
    .map((step) => `<li>${esc(step)}</li>`)
    .join("");

  msg.className = "result-message";
  if (status === "WARNING") msg.classList.add("warning");
  if (status === "CUTOFF") msg.classList.add("cutoff");
  msg.textContent = result.message || "";

  const graphs = result.graphs || {};
  renderLegend("transferLegend", [
    { color: "#07766e", label: graphs.transfer?.curve_label || "Transfer curve" },
    { color: "#a65a2c", dashed: true, label: `${graphs.transfer?.bias_label || "Bias line"} (bias line)` },
  ]);
  renderLegend("loadLegend", [
    { color: "#2f5f8f", label: graphs.load?.line_label || "DC load line" },
  ]);
  drawChart(transferChart, graphs.transfer, "transfer", status);
  drawChart(loadChart, graphs.load, "load", status);
}

async function analyze() {
  const c = currentCase();
  if (!c) return;
  const seq = ++state.seq;
  const body = { case_id: c.id, params: currentParams() };
  try {
    const result = await postJSON("/api/analyze", body);
    if (seq !== state.seq) return;
    renderResult(result);
  } catch (error) {
    if (seq !== state.seq) return;
    document.getElementById("errorBox").hidden = false;
    document.getElementById("errorBox").innerHTML =
      `<strong>เชื่อมต่อเซิร์ฟเวอร์ไม่ได้</strong><div>${esc(error.message)} — ตรวจว่ารัน <code>python -m src.server</code> อยู่</div>`;
  }
}

document.addEventListener("DOMContentLoaded", init);
