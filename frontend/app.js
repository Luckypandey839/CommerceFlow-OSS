"use strict";
const $ = id => document.getElementById(id);
let token = "", batch = null, exported = false, issuing = false;
async function api(path, data, admin = false) {
  const headers = {};
  if (admin) headers.Authorization = "Bearer " + token;
  if (data !== undefined) headers["Content-Type"] = "application/json";
  const response = await fetch("/api/v1/" + path, {
    method: data === undefined ? "GET" : "POST", headers,
    body: data === undefined ? undefined : JSON.stringify(data),
    cache: "no-store"
  });
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || "Request failed.");
  return result;
}
function notice(id, message, type="") {
  const el = $(id);
  el.textContent = message;
  el.className = "notice " + type;
  el.hidden = !message;
}
function view(admin) {
  $("public-view").hidden = admin;
  $("admin-view").hidden = !admin;
  $("nav-admin").classList.toggle("active",admin);
  $("nav-public").classList.toggle("active",!admin);
  $("nav-admin").setAttribute("aria-current",admin?"page":"false");
  $("nav-public").setAttribute("aria-current",admin?"false":"page");
}
$("nav-admin").onclick = () => view(true);
$("nav-public").onclick = () => view(false);
async function action(form, callback, target) {
  const button = form.querySelector("button[type=submit]");
  button.disabled = true;
  notice(target,"");
  try { await callback(); } catch(e) { notice(target,e.message,"error"); }
  finally { button.disabled = false; }
}
$("verify-form").onsubmit = e => {
  e.preventDefault();
  action(e.currentTarget,async () => {
    const result = await api("verify",{code:$("code").value});
    if (result.status === "not_found") {
      notice("verify-result","Code not found. Check the packaging and contact your seller if necessary.","error");
      return;
    }
    const details = "\nProduct: " + result.product + "\nBatch: " + result.reference;
    if (result.status === "first_check") notice("verify-result","Registered code · First recorded check." + details);
    else notice("verify-result","Registered code · Previously checked. Total checks: " + result.checks + ". Review packaging before trusting this product." + details,"warn");
  },"verify-result");
};
function render(data) {
  for(const key of ["issued","checked","checks"]) $(key).textContent = data[key];
  const rows = $("batch-rows"); rows.replaceChildren();
  $("empty-batches").hidden = data.batches.length > 0;
  for (const b of data.batches) {
    const tr = document.createElement("tr");
    const name = document.createElement("td");
    name.textContent = b.product;
    const ref = document.createElement("small"); ref.textContent = b.reference;
    name.append(ref); tr.append(name);
    for(const k of ["issued","checked","checks"]) {
      const td = document.createElement("td"); td.textContent = b[k]; tr.append(td);
    }
    rows.append(tr);
  }
}
async function refresh() {
  const activeToken = token;
  const data = await api("admin/summary",undefined,true);
  if (token === activeToken && token) render(data);
}
function lock() {
  if (issuing) return;
  if (batch && !exported && !window.confirm("Locking will discard the displayed codes. Have you saved them?")) return;
  token = ""; batch = null; exported = false; $("token").value = "";
  $("admin-content").hidden = true; $("login-card").hidden = false;
  $("logout").hidden = true; $("export-area").hidden = true;
  $("generated-codes").textContent = ""; $("batch-rows").replaceChildren();
  $("issue-form").reset();
  for(const key of ["issued","checked","checks"]) $(key).textContent = "0";
  notice("admin-result","");
}
$("login-form").onsubmit = e => {
  e.preventDefault();
  action(e.currentTarget,async () => {
    token = $("token").value;
    try { await refresh(); } catch(e) { token=""; throw e; }
    $("token").value = ""; $("login-card").hidden = true;
    $("admin-content").hidden = false; $("logout").hidden = false;
  },"admin-result");
};
$("logout").onclick = lock;
$("issue-form").onsubmit = e => {
  e.preventDefault();
  if(batch && !exported && !window.confirm("Replace the displayed batch? Download its CSV first if you have not already.")) return;
  action(e.currentTarget,async () => {
    issuing = true; $("logout").disabled = true;
    try {
    batch = await api("admin/batches", {product:$("product").value,reference:$("reference").value,quantity:Number($("quantity").value)},true);
    exported = false;
    $("generated-codes").textContent = batch.codes.join("\n");
    $("export-area").hidden = false;
    notice("admin-result",batch.codes.length + " codes generated. Download the CSV now.");
    try { await refresh(); } catch { notice("admin-result","Codes generated; dashboard refresh failed. Download your CSV now.","warn"); }
    } finally { issuing = false; $("logout").disabled = false; }
  },"admin-result");
};
$("refresh").onclick = async () => {
  try { await refresh(); } catch(e) { notice("admin-result",e.message,"error"); }
};
$("download").onclick = () => {
  if(!batch) return;
  // Export only generated codes and a numeric identifier: no formula-injection fields.
  const csv = "batch_id,verification_code\r\n" + batch.codes.map(c => batch.batch_id + "," + c).join("\r\n") + "\r\n";
  const url = URL.createObjectURL(new Blob([csv],{type:"text/csv;charset=utf-8"}));
  const link = document.createElement("a"); link.href=url;
  link.download = "commerceflow-batch-" + batch.batch_id + ".csv";
  link.click(); exported = true; setTimeout(() => URL.revokeObjectURL(url),1000);
};
