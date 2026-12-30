"use strict";
const $ = id => document.getElementById(id);
let adminKey = "", issued = [], page = 0;
const pageSize = 50;
function node(tag, text, cls) {
  const el = document.createElement(tag);
  if (text !== undefined) el.textContent = text;
  if (cls) el.className = cls;
  return el;
}
async function api(path, options = {}, admin = false) {
  const headers = {"Content-Type":"application/json"};
  if (admin) headers["X-Admin-Key"] = adminKey;
  const res = await fetch("/api/v1" + path, {...options, headers});
  if (!res.ok) {
    let payload; try { payload = await res.json(); } catch {}
    throw new Error(typeof payload?.detail === "string" ? payload.detail : "Request failed (" + res.status + "). Check your input.");
  }
  return res;
}
const json = async (path, options, admin) => (await api(path, options, admin)).json();
const post = data => ({method:"POST", body:JSON.stringify(data)});
function tab(admin) {
  $("verify-view").hidden = admin;
  $("admin-view").hidden = !admin;
  $("verify-tab").classList.toggle("active", !admin);
  $("admin-tab").classList.toggle("active", admin);
}
$("verify-tab").onclick = () => tab(false);
$("admin-tab").onclick = () => tab(true);
const fragment = new URLSearchParams(location.hash.slice(1));
if (fragment.has("code")) {
  $("code").value = fragment.get("code");
  history.replaceState(null, "", location.pathname);
}
$("verify-form").onsubmit = async e => {
  e.preventDefault();
  const output = $("verify-result");
  output.replaceChildren(node("p", "Checking…"));
  try {
    const r = await json("/verify", post({code:$("code").value}));
    const titles = {first_scan:"Registered code · first check",repeat_scan:"Registered code · previously checked",revoked:"Revoked code",unknown:"Code not found"};
    const panel = node("div", undefined, "result " + (r.status==="first_scan"?"":r.status==="repeat_scan"?"warn":"bad"));
    panel.append(node("strong", titles[r.status]),node("p", r.message));
    if (r.product) panel.append(node("p", r.product.name+" · "+r.product.sku),node("p","Batch: "+r.batch+" · Checks: "+r.scan_count));
    output.replaceChildren(panel);
  } catch(err) { output.replaceChildren(node("div", err.message,"result bad")); }
};
async function refresh() {
  const [stats, products, codes] = await Promise.all([
    json("/stats", {}, true), json("/products", {}, true),
    json("/codes?limit="+pageSize+"&offset="+(page*pageSize), {}, true)]);
  const labels = {products:"Products",issued:"Issued codes",verified:"Checked codes",revoked:"Revoked codes",repeat_scans:"Repeat checks"};
  $("metrics").replaceChildren(...Object.entries(labels).map(([key,label])=>{
    const metric=node("div",undefined,"metric");metric.append(node("span",label),node("b",stats[key]));return metric;
  }));
  const current=$("product").value;
  $("product").replaceChildren(new Option("Select product",""),...products.map(p=>new Option(p.name+" ("+p.sku+")",p.id)));
  if (products.some(p=>String(p.id)===current)) $("product").value=current;
  $("registry").replaceChildren(...codes.map(c=>{
    const tr=node("tr");[c.id,c.sku,"…"+c.hint,c.batch,c.scan_count,c.revoked_at?"Revoked":"Active"].forEach(v=>tr.append(node("td",v)));
    const td=node("td"),btn=node("button","Revoke","secondary");btn.disabled=Boolean(c.revoked_at);
    btn.onclick=()=>run(async()=>{if(!confirm("Revoke code #"+c.id+"? This cannot be undone."))return;await json("/codes/"+c.id+"/revoke",post({}),true);await refresh();message("Code revoked.");});
    td.append(btn);tr.append(td);return tr;
  }));
  if(!codes.length){const tr=node("tr"),td=node("td","No codes on this page.");td.colSpan=7;tr.append(td);$("registry").append(tr);}
  $("page-label").textContent="Page "+(page+1);
  $("prev").disabled=page===0;
  $("next").disabled=(page+1)*pageSize>=stats.issued;
}
function message(s) {$("admin-msg").textContent=s;}
async function run(fn) {try {await fn();}catch(err){message(err.message);}}
$("auth-form").onsubmit=async e=>{
  e.preventDefault();adminKey=$("key").value;
  try { await refresh(); $("auth-panel").hidden=true;$("dashboard").hidden=false;$("logout").hidden=false;$("key").value="";$("auth-msg").textContent="";}
  catch(err){adminKey="";$("auth-msg").textContent=err.message;}
};
$("logout").onclick=()=>{adminKey="";issued=[];page=0;$("issued").replaceChildren();$("issued-panel").hidden=true;$("dashboard").hidden=true;$("logout").hidden=true;$("auth-panel").hidden=false;message("");};
$("product-form").onsubmit=e=>{e.preventDefault();run(async()=>{await json("/products",post({sku:$("sku").value,name:$("name").value}),true);e.target.reset();await refresh();message("Product registered.");});};
function download(blob,name) {const url=URL.createObjectURL(blob),a=node("a");a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
$("issue-form").onsubmit=e=>{e.preventDefault();run(async()=>{
  const r=await json("/codes",post({product_id:Number($("product").value),batch:$("batch").value,quantity:Number($("quantity").value)}),true);
  issued.push(...r.codes);$("issued-panel").hidden=false;
  $("issued").replaceChildren(...issued.map(c=>{
    const row=node("div",undefined,"issued-row"),code=node("code",c.code),btn=node("button","Download QR","secondary");
    btn.onclick=()=>run(async()=>download(await (await api("/qr",post({code:c.code}),true)).blob(),"commerceflow-qr-"+c.id+".svg"));
    row.append(code,btn);return row;
  }));
  page=0;await refresh();message(r.codes.length+" code(s) issued.");
});};
function csvCell(value) {
  let s=String(value);
  if (/^[=+@\-\t\r\n]/.test(s)) s="'"+s;
  return '"'+s.replaceAll('"','""')+'"';
}
$("download-csv").onclick=()=>download(new Blob([["id","code","batch","verification_url"].join(",")+"\r\n"+issued.map(c=>[c.id,c.code,c.batch,c.verification_url].map(csvCell).join(",")).join("\r\n")],{type:"text/csv;charset=utf-8"}),"commerceflow-issued.csv");
$("refresh").onclick=()=>run(refresh);
$("prev").onclick=()=>run(async()=>{if(page>0)page--;await refresh();});
$("next").onclick=()=>run(async()=>{page++;await refresh();});
