// Herbicide Product Explorer - vanilla ES module, no build step.
const $ = (s, r = document) => r.querySelector(s);
const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const MAX_SEL = 8, MAX_COMPARE = 4;
const TABS = [["products", "Products"], ["ingredients", "Ingredients"], ["moa", "Modes of action"], ["labels", "Labels"], ["reports", "Reports"], ["about", "Sources & about"]];

let D = { products: [], ingredients: [], moa: [], meta: {} };
const S = { tab: "products", q: "", status: "Active", moa: "", company: "", site: "", rup: "", sort: "name", sel: [], sub: "compare", size: "4x6", labels: {}, plan: {} };

// ---------------------------------------------------------------- URL state
const KEYS = ["tab", "q", "status", "moa", "company", "site", "rup", "sort", "sub", "size"];
function readHash() {
  const p = new URLSearchParams(location.hash.slice(1));
  KEYS.forEach((k) => p.has(k) && (S[k] = p.get(k)));
  if (p.has("sel")) S.sel = p.get("sel").split(",").filter((r) => D.products.some((x) => x.reg === r)).slice(0, MAX_SEL);
}
function writeHash() {
  const p = new URLSearchParams();
  const def = { tab: "products", q: "", status: "Active", moa: "", company: "", site: "", rup: "", sort: "name", sub: "compare", size: "4x6" };
  KEYS.forEach((k) => S[k] !== def[k] && p.set(k, S[k]));
  if (S.sel.length) p.set("sel", S.sel.join(","));
  history.replaceState(null, "", p.toString() ? "#" + p : location.pathname + location.search);
}

// ----------------------------------------------------------------- helpers
const byReg = (r) => D.products.find((p) => p.reg === r);
const sel = () => S.sel.map(byReg).filter(Boolean);
const moaChips = (p) => (p.moa.length ? p.moa.map((m) => `<span class="chip moa" title="HRAC Group ${esc(m)}">Group ${esc(m)}</span>`).join("") : `<span class="chip">MoA not classified</span>`);
const aiText = (p) => p.ais.map((a) => `${esc(a.name)}${a.pct != null ? ` ${a.pct}%` : ""}`).join(", ") || "—";
const fmtDate = (d) => (d ? new Date(d + "T00:00:00").toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" }) : "—");
const uniq = (a) => [...new Set(a)].sort((x, y) => String(x).localeCompare(String(y), undefined, { numeric: true }));
const moaDesc = (c) => D.moa.find((g) => g.code === c)?.desc || "";

function filtered() {
  const q = S.q.trim().toLowerCase();
  let r = D.products.filter((p) =>
    (!S.status || p.status === S.status) &&
    (!S.moa || p.moa.includes(S.moa)) &&
    (!S.company || p.company === S.company) &&
    (!S.site || p.sites.includes(S.site)) &&
    (!S.rup || String(p.rup) === S.rup) &&
    (!q || [p.name, p.reg, p.company, ...p.ais.map((a) => a.name + " " + a.cas), ...p.pests].join(" ").toLowerCase().includes(q)));
  const k = { name: (a, b) => a.name.localeCompare(b.name), reg: (a, b) => a.reg.localeCompare(b.reg, undefined, { numeric: true }), date: (a, b) => (b.regDate || "").localeCompare(a.regDate || "") };
  return r.sort(k[S.sort] || k.name);
}

// -------------------------------------------------------------------- views
function viewProducts() {
  const list = filtered();
  const opt = (v, cur, lbl) => `<option value="${esc(v)}" ${cur === v ? "selected" : ""}>${esc(lbl ?? v)}</option>`;
  const moas = uniq(D.products.flatMap((p) => p.moa));
  return `<div class="panel"><div class="filters">
    <label class="f wide">Search name, EPA reg. no., ingredient, CAS, company, pest<input id="q" type="search" value="${esc(S.q)}" placeholder="e.g. atrazine, 100-1234, waterhemp"></label>
    <label class="f">Status<select data-f="status">${opt("", S.status, "All")}${opt("Active", S.status)}${opt("Cancelled", S.status)}</select></label>
    <label class="f">HRAC group<select data-f="moa">${opt("", S.moa, "Any")}${moas.map((m) => opt(m, S.moa, "Group " + m)).join("")}</select></label>
    <label class="f">Company<select data-f="company">${opt("", S.company, "Any")}${uniq(D.products.map((p) => p.company)).map((c) => opt(c, S.company)).join("")}</select></label>
    <label class="f">Use site<select data-f="site">${opt("", S.site, "Any")}${uniq(D.products.flatMap((p) => p.sites)).map((c) => opt(c, S.site)).join("")}</select></label>
    <label class="f">Restricted use<select data-f="rup">${opt("", S.rup, "Any")}${opt("true", S.rup, "RUP only")}${opt("false", S.rup, "Not RUP")}</select></label>
  </div>
  <div class="bar"><span id="count">${list.length.toLocaleString()} of ${D.products.length.toLocaleString()} products</span>
    <span><label>Sort <select data-f="sort" style="width:auto">${opt("name", S.sort, "Name")}${opt("reg", S.sort, "EPA Reg. No.")}${opt("date", S.sort, "Newest registered")}</select></label>
    <button class="btn sm" data-a="csv-results">Download CSV</button> <button class="btn sm" data-a="reset">Reset</button></span></div></div>
  <div class="grid" style="margin-top:12px" id="results">${cards(list)}</div>`;
}
function cards(list) {
  if (!list.length) return `<div class="empty panel" style="grid-column:1/-1">No products match these filters.</div>`;
  return list.slice(0, 120).map((p) => `<article class="card">
    <h3>${esc(p.name)}</h3>
    <div class="meta">EPA Reg. No. ${esc(p.reg)} · ${esc(p.company)}</div>
    <div>${p.status === "Cancelled" ? '<span class="chip canc">Cancelled</span>' : ""}${p.rup ? '<span class="chip rup">RUP</span>' : ""}${moaChips(p)}</div>
    <div class="meta">${aiText(p)}</div>
    <div class="row"><button class="btn sm" data-a="detail" data-r="${esc(p.reg)}">Details</button>
      <button class="btn sm ${S.sel.includes(p.reg) ? "on" : ""}" data-a="toggle" data-r="${esc(p.reg)}">${S.sel.includes(p.reg) ? "✓ Selected" : "+ Select"}</button></div></article>`).join("")
    + (list.length > 120 ? `<div class="empty" style="grid-column:1/-1">Showing the first 120. Narrow the search to see more.</div>` : "");
}

function viewIngredients() {
  const q = S.q.trim().toLowerCase();
  const rows = D.ingredients.filter((i) => !q || (i.name + i.cas).toLowerCase().includes(q));
  return `<div class="panel"><label class="f">Search ingredients<input id="q" type="search" value="${esc(S.q)}"></label></div>
  <div class="scroll" style="margin-top:12px"><table><thead><tr><th>Active ingredient</th><th>CAS</th><th>HRAC group</th><th>Products</th><th>Active</th><th>EPA</th></tr></thead><tbody>
  ${rows.map((i) => `<tr><td>${esc(i.name)}</td><td>${esc(i.cas)}</td><td>${i.moa.map((m) => `<span class="chip moa">${esc(m)}</span>`).join("") || "—"}</td>
  <td><button class="btn sm" data-a="byai" data-v="${esc(i.name)}">${i.products}</button></td><td>${i.active}</td><td><a href="${esc(i.chemSearchUrl)}" target="_blank" rel="noopener">Chemical Search</a></td></tr>`).join("")}
  </tbody></table></div>`;
}

function viewMoa() {
  return `<div class="panel"><h2>HRAC modes of action</h2><p class="meta">Rotating or mixing <em>effective</em> modes of action is a core resistance-management practice. Groups follow the HRAC Global numeric system; the legacy WSSA letter is shown where available.</p></div>
  <div class="scroll" style="margin-top:12px"><table><thead><tr><th>Group</th><th>Legacy WSSA</th><th>Mode of action</th><th>Products here</th></tr></thead><tbody>
  ${D.moa.map((g) => { const n = D.products.filter((p) => p.moa.includes(g.code)).length; return `<tr><td><span class="chip moa">${esc(g.code)}</span></td><td>${esc(g.wssa)}</td><td>${esc(g.desc)}</td><td>${n ? `<button class="btn sm" data-a="bymoa" data-v="${esc(g.code)}">${n}</button>` : 0}</td></tr>`; }).join("")}
  </tbody></table></div>`;
}

function viewAbout() {
  const m = D.meta;
  return `<div class="panel stack"><h2>Sources & updates</h2>
  <p>Data generated <strong>${esc(m.generated ? new Date(m.generated).toLocaleString() : "unknown")}</strong>. A scheduled job rebuilds it from these public sources:</p>
  <ul>${(m.sources || []).map((s) => `<li>${s.url ? `<a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(s.name)}</a>` : esc(s.name)} <span class="meta">(retrieved ${esc(s.retrieved)})</span></li>`).join("")}</ul>
  <p>Each product links to its <strong>EPA Pesticide Product Label System (PPLS)</strong> record, where the EPA-accepted label PDF lives. This tool does not host or reproduce labels.</p>
  <h3>Limits to keep in mind</h3><ul>
  <li>Federal registration does not mean a product is approved in your state; some states restrict or require additional registration.</li>
  <li>Mode-of-action groups come from the HRAC master list and are matched by active-ingredient name. ${m.unmatchedMoa?.length ? `Not matched: ${esc(m.unmatchedMoa.join(", "))}.` : ""} Check unmatched ingredients before relying on them.</li>
  <li>Resistance depends on the weed species and field history. See the <a href="https://www.weedscience.org" target="_blank" rel="noopener">International Herbicide-Resistant Weed Database</a> for species-specific cases.</li>
  <li>Reference labels and reports made here are convenience documents, <strong>not</strong> EPA-accepted labeling.</li></ul></div>`;
}

// ------------------------------------------------------------------- labels
function labelData(p) {
  return { lot: "", size: "", received: "", location: "", notes: "", ...(S.labels[p.reg] || {}) };
}
function labelHtml(p) {
  const L = labelData(p);
  return `<section class="label ${S.size === "letter" ? "letter" : ""}">
    <div class="band"><span>REFERENCE LABEL</span><span>EPA Reg. No. ${esc(p.reg)}</span></div>
    <div class="nm">${esc(p.name)}</div>
    <div>${esc(p.company)}${p.form ? " · " + esc(p.form) : ""}</div>
    <div class="row2">${p.moa.length ? `<div><div style="font-size:.65rem;font-weight:700">HRAC GROUP</div><div class="moabig">${esc(p.moa.join(" + "))}</div></div>` : ""}
      <div style="flex:1">${p.rup ? '<div class="rupb">RESTRICTED USE PESTICIDE</div>' : ""}${p.tox ? `<div style="margin-top:4px"><b>Tox:</b> ${esc(p.tox)}</div>` : ""}${p.status === "Cancelled" ? '<div class="rupb" style="margin-top:4px">EPA STATUS: CANCELLED</div>' : ""}</div></div>
    <table><thead><tr><th>Active ingredient</th><th>%</th><th>HRAC</th></tr></thead><tbody>
      ${p.ais.map((a) => `<tr><td>${esc(a.name)}</td><td>${a.pct ?? ""}</td><td>${esc(a.moa.join(", ") || "—")}</td></tr>`).join("")}</tbody></table>
    ${p.sites.length ? `<div><b>Registered sites (EPA data):</b> ${esc(p.sites.slice(0, 8).join("; "))}${p.sites.length > 8 ? "…" : ""}</div>` : ""}
    <table class="fill"><tbody>
      <tr><td><b>Lot / batch</b></td><td>${esc(L.lot)}</td><td><b>Container size</b></td><td>${esc(L.size)}</td></tr>
      <tr><td><b>Received</b></td><td>${esc(L.received)}</td><td><b>Stored at</b></td><td>${esc(L.location)}</td></tr></tbody></table>
    ${L.notes ? `<div><b>Notes:</b> ${esc(L.notes)}</div>` : ""}
    <div class="fine"><b>This is a reference label, not the EPA-accepted label.</b> Read and follow the product's own label before use; the label is the law. Official label: ${esc(p.pplsUrl)}<br>Data: EPA PPIS, HRAC · printed ${esc(new Date().toLocaleDateString())}${D.meta.sample ? " · SAMPLE DATA" : ""}</div>
  </section>`;
}
function viewLabels() {
  const items = sel();
  if (!items.length) return `<div class="panel empty">Select one or more products on the Products tab, then come back to make labels.<br><br><button class="btn pri" data-a="tab" data-v="products">Browse products</button></div>`;
  return `<div class="two"><div class="stack">
    <div class="panel stack"><h2>Reference labels</h2>
      <p class="meta">Printable container / tank / shelf labels with the key identifiers and mode-of-action group. Fill in your own lot and storage details.</p>
      <label class="f">Label size<select data-f="size"><option value="4x6" ${S.size === "4x6" ? "selected" : ""}>4 × 6 in</option><option value="letter" ${S.size === "letter" ? "selected" : ""}>Letter width</option></select></label>
      <button class="btn pri" data-a="print" data-v="labels">Print / save as PDF</button></div>
    ${items.map((p) => { const L = labelData(p); return `<div class="panel stack"><b>${esc(p.name)}</b>
      <label class="f">Lot / batch<input data-l="${esc(p.reg)}" data-k="lot" value="${esc(L.lot)}"></label>
      <label class="f">Container size<input data-l="${esc(p.reg)}" data-k="size" value="${esc(L.size)}" placeholder="2.5 gal"></label>
      <label class="f">Date received<input type="date" data-l="${esc(p.reg)}" data-k="received" value="${esc(L.received)}"></label>
      <label class="f">Storage location<input data-l="${esc(p.reg)}" data-k="location" value="${esc(L.location)}"></label>
      <label class="f">Notes<textarea rows="2" data-l="${esc(p.reg)}" data-k="notes">${esc(L.notes)}</textarea></label></div>`; }).join("")}
  </div><div id="label-preview">${items.map(labelHtml).join("")}</div></div>`;
}

// ------------------------------------------------------------------ reports
function compareSheet(items) {
  const rows = [["EPA Reg. No.", (p) => esc(p.reg)], ["Company", (p) => esc(p.company)], ["Status", (p) => esc(p.status)],
    ["Registered", (p) => fmtDate(p.regDate)], ["Restricted use", (p) => (p.rup ? "Yes" : "No")], ["Toxicity", (p) => esc(p.tox || "—")], ["Formulation", (p) => esc(p.form || "—")],
    ["Active ingredients", (p) => p.ais.map((a) => `${esc(a.name)}${a.pct != null ? ` (${a.pct}%)` : ""}`).join("<br>") || "—"],
    ["HRAC groups", (p) => esc(p.moa.join(", ") || "Not classified")], ["Registered sites", (p) => esc(p.sites.join("; ") || "—")], ["Target pests", (p) => esc(p.pests.join("; ") || "—")]];
  return `<div class="sheet"><h2>Product comparison</h2><p>${stamp()}</p><table><thead><tr><th></th>${items.map((p) => `<th>${esc(p.name)}</th>`).join("")}</tr></thead><tbody>
    ${rows.map(([h, f]) => `<tr><th>${h}</th>${items.map((p) => `<td>${f(p)}</td>`).join("")}</tr>`).join("")}</tbody></table>${disclaimer()}</div>`;
}
function rotationData(items) {
  const count = {};
  items.forEach((p) => p.moa.forEach((m) => (count[m] = (count[m] || []).concat(p.name))));
  return count;
}
function rotationSheet(items) {
  const count = rotationData(items);
  const reps = Object.entries(count).filter(([, v]) => v.length > 1);
  const unk = items.filter((p) => !p.moa.length);
  return `<div class="sheet"><h2>Mode-of-action rotation report</h2><p>${stamp()}</p>
  <h3>Program</h3><table><thead><tr><th>Order</th><th>Product</th><th>Timing / note (yours)</th><th>HRAC groups</th></tr></thead><tbody>
  ${items.map((p, i) => `<tr><td>${i + 1}</td><td>${esc(p.name)}<br><small>${esc(p.reg)}</small></td><td>${esc(S.plan[p.reg] || "")}</td><td>${esc(p.moa.join(", ") || "Not classified")}</td></tr>`).join("")}</tbody></table>
  <h3>Groups used</h3><table><thead><tr><th>Group</th><th>Mode of action</th><th>Products</th></tr></thead><tbody>
  ${Object.entries(count).map(([g, v]) => `<tr><td>${esc(g)}</td><td>${esc(moaDesc(g))}</td><td>${esc(v.join("; "))}${v.length > 1 ? ' <span class="flag">repeated</span>' : ""}</td></tr>`).join("") || "<tr><td colspan=3>None classified</td></tr>"}</tbody></table>
  <h3>Findings</h3><ul>
  <li>${Object.keys(count).length} distinct HRAC group(s) across ${items.length} product(s).</li>
  ${reps.map(([g, v]) => `<li>Group ${esc(g)} appears in ${v.length} products (${esc(v.join(", "))}). Repeated use of one mode of action increases selection pressure for resistance.</li>`).join("")}
  ${unk.map((p) => `<li>${esc(p.name)} has no HRAC classification in the data. Check its label.</li>`).join("")}</ul>
  <p><small>Premix products count each of their groups. Whether a group is <em>effective</em> depends on the weed species and local resistance; this report does not assess that. See weedscience.org.</small></p>${disclaimer()}</div>`;
}
function summarySheet(items) {
  return `<div class="sheet"><h2>Product summary</h2><p>${stamp()}</p>${items.map((p) => `<h3>${esc(p.name)} — EPA Reg. No. ${esc(p.reg)}</h3>
  <p>${esc(p.company)} · ${esc(p.status)}${p.rup ? " · Restricted use" : ""} · HRAC ${esc(p.moa.join(", ") || "n/a")}<br>Active: ${aiText(p)}<br>Sites: ${esc(p.sites.join("; ") || "—")}<br>Pests: ${esc(p.pests.join("; ") || "—")}<br>EPA record: ${esc(p.pplsUrl)}</p>`).join("")}${disclaimer()}</div>`;
}
const stamp = () => `Generated ${esc(new Date().toLocaleString())} from EPA PPIS and HRAC data (built ${esc(D.meta.generated ? new Date(D.meta.generated).toLocaleDateString() : "unknown")})${D.meta.sample ? " — <b>SAMPLE DATA, not real EPA records</b>" : ""}.`;
const disclaimer = () => `<p><small><b>Reference report only.</b> Not EPA-accepted labeling and not a recommendation. Always follow the current product label and your state's requirements.</small></p>`;

function viewReports() {
  const items = sel();
  if (!items.length) return `<div class="panel empty">Select products on the Products tab to build reports. Pick up to ${MAX_COMPARE} for a comparison.<br><br><button class="btn pri" data-a="tab" data-v="products">Browse products</button></div>`;
  const subs = [["compare", "Comparison"], ["rotation", "MoA rotation"], ["summary", "Summary"]];
  const body = S.sub === "compare" ? compareSheet(items.slice(0, MAX_COMPARE)) : S.sub === "rotation" ? rotationSheet(items) : summarySheet(items);
  return `<div class="sub">${subs.map(([k, l]) => `<button class="btn ${S.sub === k ? "on" : ""}" data-a="sub" data-v="${k}">${l}</button>`).join("")}
    <span style="flex:1"></span><button class="btn" data-a="csv-report">Download CSV</button><button class="btn pri" data-a="print" data-v="report">Print / save as PDF</button></div>
  ${S.sub === "compare" && items.length > MAX_COMPARE ? `<p class="note">Comparison shows the first ${MAX_COMPARE} selected products.</p>` : ""}
  ${S.sub === "rotation" ? `<div class="panel stack" style="margin-bottom:12px"><b>Optional: add a timing note for each product</b>${items.map((p) => `<label class="f">${esc(p.name)}<input data-plan="${esc(p.reg)}" value="${esc(S.plan[p.reg] || "")}" placeholder="e.g. Pre-emergence, April"></label>`).join("")}</div>` : ""}
  <div id="report-body">${body}</div>`;
}

// ------------------------------------------------------------------ dialogs
function detail(reg) {
  const p = byReg(reg); if (!p) return;
  $("#dlg").innerHTML = `<div class="dbody"><div class="dhead"><div><h2>${esc(p.name)}</h2><div class="meta">EPA Reg. No. ${esc(p.reg)}</div></div><button class="btn sm" data-a="close" aria-label="Close">✕</button></div>
  <div style="margin-top:8px">${p.status === "Cancelled" ? '<span class="chip canc">Cancelled ' + fmtDate(p.canDate) + "</span>" : '<span class="chip">Active</span>'}${p.rup ? '<span class="chip rup">Restricted use</span>' : ""}${moaChips(p)}</div>
  <dl><dt>Company</dt><dd>${esc(p.company)} (${esc(p.companyNo)})</dd><dt>Registered</dt><dd>${fmtDate(p.regDate)}</dd><dt>Formulation</dt><dd>${esc(p.form || "—")}</dd><dt>Toxicity</dt><dd>${esc(p.tox || "—")}</dd>
  <dt>Active ingredients</dt><dd>${p.ais.map((a) => `${esc(a.name)}${a.pct != null ? ` — ${a.pct}%` : ""}${a.cas ? ` <span class="meta">CAS ${esc(a.cas)}</span>` : ""}${a.moa.length ? ` <span class="chip moa">${esc(a.moa.join(", "))}</span>` : ""}`).join("<br>") || "—"}</dd>
  <dt>Registered sites</dt><dd>${esc(p.sites.join("; ") || "—")}</dd><dt>Target pests</dt><dd>${esc(p.pests.join("; ") || "—")}</dd></dl>
  <p><a class="btn pri" style="text-decoration:none;display:inline-block" href="${esc(p.pplsUrl)}" target="_blank" rel="noopener">Open EPA label record (PPLS) ↗</a>
  <button class="btn" data-a="toggle" data-r="${esc(p.reg)}">${S.sel.includes(p.reg) ? "Remove from selection" : "Add to selection"}</button>
  <button class="btn" data-a="label-now" data-r="${esc(p.reg)}">Make reference label</button></p>
  <p class="meta">The EPA-accepted label is the legal document. Confirm state registration before use.</p></div>`;
  $("#dlg").showModal();
}

// ------------------------------------------------------------------ exports
function download(name, text, type = "text/csv") {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([text], { type }));
  a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}
const csvCell = (v) => { let s = String(v ?? ""); if (/^[=+\-@\t\r]/.test(s)) s = "'" + s; return /[",\n\r]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s; };
const toCsv = (rows) => rows.map((r) => r.map(csvCell).join(",")).join("\r\n");
function productRows(list) {
  return [["EPA Reg No", "Product", "Company", "Status", "Registered", "Cancelled", "RUP", "Active ingredients", "HRAC groups", "Sites", "Pests", "EPA record"],
    ...list.map((p) => [p.reg, p.name, p.company, p.status, p.regDate || "", p.canDate || "", p.rup ? "Yes" : "No", p.ais.map((a) => `${a.name}${a.pct != null ? ` ${a.pct}%` : ""}`).join("; "), p.moa.join("; "), p.sites.join("; "), p.pests.join("; "), p.pplsUrl])];
}
function print(html) {
  $("#print-root").innerHTML = html;
  window.print();
  setTimeout(() => ($("#print-root").innerHTML = ""), 500);
}

// -------------------------------------------------------------------- shell
function render() {
  $("#tabs").innerHTML = TABS.map(([k, l]) => `<button data-a="tab" data-v="${k}" ${S.tab === k ? 'aria-current="page"' : ""}>${l}${k === "reports" || k === "labels" ? (S.sel.length ? ` (${S.sel.length})` : "") : ""}</button>`).join("");
  $("#main").innerHTML = { products: viewProducts, ingredients: viewIngredients, moa: viewMoa, labels: viewLabels, reports: viewReports, about: viewAbout }[S.tab]();
  $("#banner").innerHTML = D.meta.sample ? "<strong>Sample data.</strong> You are looking at fictional test products, not real EPA records. Run the data pipeline (see README) to load live data." : "";
  const t = $("#tray"), items = sel();
  t.classList.toggle("show", items.length > 0 && !["labels", "reports"].includes(S.tab));
  t.innerHTML = `<div class="items"><b>Selected:</b> ${items.map((p) => `<span class="pill">${esc(p.name)} <button data-a="toggle" data-r="${esc(p.reg)}" aria-label="Remove ${esc(p.name)}">✕</button></span>`).join("")}</div>
    <button class="btn" data-a="tab" data-v="labels">Make labels</button><button class="btn pri" data-a="tab" data-v="reports">Build report</button><button class="btn sm" data-a="clear">Clear</button>`;
  writeHash();
}
function refreshResults() {
  const list = filtered();
  $("#results").innerHTML = cards(list);
  $("#count").textContent = `${list.length.toLocaleString()} of ${D.products.length.toLocaleString()} products`;
  writeHash();
}
function toggle(reg) {
  if (S.sel.includes(reg)) S.sel = S.sel.filter((r) => r !== reg);
  else if (S.sel.length >= MAX_SEL) return alertNote(`You can select up to ${MAX_SEL} products.`);
  else S.sel.push(reg);
  render();
}
function alertNote(msg) { const b = $("#banner"); const old = b.innerHTML; b.textContent = msg; setTimeout(() => (b.innerHTML = old), 2500); }
function go(tab, patch = {}) { Object.assign(S, patch, { tab }); render(); scrollTo(0, 0); }

document.addEventListener("click", (e) => {
  const el = e.target.closest("[data-a]"); if (!el) return;
  const a = el.dataset.a, v = el.dataset.v, r = el.dataset.r;
  if (a === "tab") go(v);
  else if (a === "detail") detail(r);
  else if (a === "toggle") { toggle(r); if ($("#dlg").open) { $("#dlg").close(); } }
  else if (a === "close") $("#dlg").close();
  else if (a === "clear") { S.sel = []; render(); }
  else if (a === "reset") { Object.assign(S, { q: "", status: "Active", moa: "", company: "", site: "", rup: "", sort: "name" }); render(); }
  else if (a === "sub") { S.sub = v; render(); }
  else if (a === "byai") go("products", { q: v, status: "" });
  else if (a === "bymoa") go("products", { moa: v, q: "", status: "Active" });
  else if (a === "label-now") { if (!S.sel.includes(r)) S.sel.push(r); $("#dlg").close(); go("labels"); }
  else if (a === "csv-results") download("herbicide-products.csv", toCsv(productRows(filtered())));
  else if (a === "csv-report") download("herbicide-report.csv", toCsv(productRows(S.sub === "compare" ? sel().slice(0, MAX_COMPARE) : sel())));
  else if (a === "print") print(v === "labels" ? $("#label-preview").innerHTML : $("#report-body").innerHTML);
});
document.addEventListener("input", (e) => {
  const t = e.target;
  if (t.id === "q") { S.q = t.value; S.tab === "products" ? refreshResults() : render(); if (S.tab !== "products") $("#q").focus(); }
  else if (t.dataset.l) { (S.labels[t.dataset.l] ||= {})[t.dataset.k] = t.value; $("#label-preview").innerHTML = sel().map(labelHtml).join(""); }
  else if (t.dataset.plan !== undefined) { S.plan[t.dataset.plan] = t.value; $("#report-body").innerHTML = rotationSheet(sel()); }
});
document.addEventListener("change", (e) => {
  const f = e.target.dataset.f; if (!f) return;
  S[f] = e.target.value;
  f === "size" ? ($("#label-preview").innerHTML = sel().map(labelHtml).join("")) && writeHash() : S.tab === "products" ? refreshResults() : render();
});
$("#dlg").addEventListener("click", (e) => e.target === $("#dlg") && $("#dlg").close());
addEventListener("hashchange", () => { readHash(); render(); });

async function init() {
  try {
    const get = (n) => fetch(`data/${n}.json`).then((r) => { if (!r.ok) throw new Error(`${n}.json: HTTP ${r.status}`); return r.json(); });
    const [products, ingredients, moa, meta] = await Promise.all(["products", "ingredients", "moa", "meta"].map(get));
    D = { products, ingredients, moa, meta };
  } catch (err) {
    $("#main").innerHTML = `<div class="panel"><h2>Could not load data</h2><p>${esc(err.message)}</p><p>Serve this folder over HTTP (for example <code>python3 -m http.server -d public</code>) and make sure <code>public/data/*.json</code> exists. Opening index.html directly from disk blocks the data files.</p></div>`;
    return;
  }
  readHash(); render();
}
init();
