const API = "http://localhost:8000";
let chart;

function showToast(text, isError=false){
  const el = document.getElementById("msg");
  if(!el) return;
  el.style.display = "block";
  el.innerText = text;
  el.style.borderColor = isError ? "rgba(239,68,68,.55)" : "rgba(34,197,94,.45)";
}

function setText(id, text){
  const el = document.getElementById(id);
  if(el) el.innerText = text || "";
}

function saveToken(t){ localStorage.setItem("token", t); }
function getToken(){ return localStorage.getItem("token"); }

function authHeaders(){
  return { "Content-Type":"application/json", "Authorization":"Bearer " + getToken() };
}

function decodeJwtPayload(token){
  const parts = (token || "").split(".");
  if(parts.length !== 3) return null;
  const payload = parts[1].replace(/-/g, "+").replace(/_/g, "/");
  const json = atob(payload);
  return JSON.parse(json);
}

function getRoleFromToken(){
  const payload = decodeJwtPayload(getToken());
  return payload?.role || "user";
}

function switchTab(mode){
  const isLogin = mode === "login";
  document.getElementById("tabLogin")?.classList.toggle("active", isLogin);
  document.getElementById("tabRegister")?.classList.toggle("active", !isLogin);

  document.getElementById("registerFields").style.display = isLogin ? "none" : "block";
  document.getElementById("btnLogin").style.display = isLogin ? "inline-block" : "none";
  document.getElementById("btnRegister").style.display = isLogin ? "none" : "inline-block";

  const msg = document.getElementById("msg");
  if(msg) msg.style.display = "none";
  onRoleChange();
}

function onRoleChange(){
  const roleEl = document.getElementById("role");
  if(!roleEl) return;
  const isAdmin = roleEl.value === "admin";
  document.getElementById("adminKeyWrap").style.display = isAdmin ? "block" : "none";
}

async function register(){
  const email = document.getElementById("email").value.trim();
  const password = document.getElementById("password").value;
  const role = document.getElementById("role")?.value || "user";
  const admin_key = document.getElementById("admin_key")?.value?.trim() || null;

  const payload = { email, password, role };
  if(role === "admin") payload.admin_key = admin_key;

  const r = await fetch(API + "/auth/register", {
    method:"POST",
    headers:{ "Content-Type":"application/json" },
    body: JSON.stringify(payload)
  });

  const data = await r.json();
  if(!r.ok) return showToast(data.detail || "Register failed", true);

  saveToken(data.access_token);
  window.location = "dashboard.html";
}

async function login(){
  const email = document.getElementById("email").value.trim();
  const password = document.getElementById("password").value;

  const r = await fetch(API + "/auth/login", {
    method:"POST",
    headers:{ "Content-Type":"application/json" },
    body: JSON.stringify({email, password})
  });

  const data = await r.json();
  if(!r.ok) return showToast(data.detail || "Login failed", true);

  saveToken(data.access_token);
  window.location = "dashboard.html";
}

function logout(){
  localStorage.removeItem("token");
  window.location = "index.html";
}

async function addCost(){
  const service = document.getElementById("service").value;
  const date = document.getElementById("date").value;
  const amount = parseFloat(document.getElementById("amount").value || "0");

  const r = await fetch(API + "/costs", {
    method:"POST",
    headers: authHeaders(),
    body: JSON.stringify({service, date, amount, currency:"USD"})
  });

  const data = await r.json();
  setText("addMsg", r.ok ? "✅ Cost added" : (data.detail || "Error"));
}

async function uploadCSV(){
  const inp = document.getElementById("csvFile");
  if(!inp.files || inp.files.length === 0){
    return setText("csvMsg", "Please choose a CSV file first.");
  }

  const fd = new FormData();
  fd.append("file", inp.files[0]);

  setText("csvMsg", "Uploading...");
  const r = await fetch(API + "/costs/upload-csv", {
    method: "POST",
    headers: { "Authorization":"Bearer " + getToken() },
    body: fd
  });

  const data = await r.json();
  if(!r.ok) return setText("csvMsg", "❌ " + (data.detail || "Upload failed"));

  setText("csvMsg", `✅ Uploaded. Inserted rows: ${data.inserted}`);

  // Optional: auto fill trend date range to last 30 days if empty
  const fromEl = document.getElementById("from");
  const toEl = document.getElementById("to");
  if(fromEl && toEl && !fromEl.value && !toEl.value){
    const today = new Date();
    const past = new Date(today.getTime() - 29*24*60*60*1000);
    toEl.value = today.toISOString().slice(0,10);
    fromEl.value = past.toISOString().slice(0,10);
  }
}

async function setBudget(){
  const service = document.getElementById("b_service").value;
  const month = document.getElementById("b_month").value.trim();
  const limit = parseFloat(document.getElementById("b_limit").value || "0");

  const r = await fetch(API + "/budgets", {
    method:"PUT",
    headers: authHeaders(),
    body: JSON.stringify({service, month, limit, currency:"USD"})
  });

  const data = await r.json();
  setText("budgetMsg", r.ok ? "✅ Budget saved" : (data.detail || "Error"));
}

async function loadTrend(){
  const service = document.getElementById("t_service").value;
  const granularity = document.getElementById("granularity").value;
  const from = document.getElementById("from").value;
  const to = document.getElementById("to").value;

  if(!from || !to) return alert("Select From and To dates.");

  const url = `${API}/analytics/trend?service=${service}&granularity=${granularity}&from_date=${from}&to_date=${to}`;
  const r = await fetch(url, { headers: { "Authorization":"Bearer " + getToken() }});
  const data = await r.json();
  if(!r.ok) return alert(data.detail || "Error");

  const labels = data.data.map(x => x.bucket);
  const values = data.data.map(x => x.total);

  const ctx = document.getElementById("chart");
  if(chart) chart.destroy();

  chart = new Chart(ctx, {
    type: "line",
    data: { labels, datasets: [{ label: "Cost", data: values }] },
    options: {
      responsive: true,
      plugins: { legend: { display: true } }
    }
  });
}

async function loadAlerts(){
  const month = document.getElementById("a_month").value.trim();
  const r = await fetch(`${API}/alerts?month=${month}`, {
    headers: { "Authorization":"Bearer " + getToken() }
  });

  const data = await r.json();
  const box = document.getElementById("alertsBox");
  if(box) box.innerText = JSON.stringify(data, null, 2);
}

/* Init logic */
(function init(){
  // index.html default tab
  if(location.pathname.endsWith("index.html") || location.pathname.endsWith("/")){
    switchTab("login");
    return;
  }

  // dashboard protection + RBAC UI
  if(location.pathname.endsWith("dashboard.html")){
    const token = getToken();
    if(!token) return window.location = "index.html";

    const role = getRoleFromToken();
    const badge = document.getElementById("roleBadge");
    if(badge) badge.innerText = role.toUpperCase();

    const budgetCard = document.getElementById("budgetCard");
    if(role !== "admin" && budgetCard) budgetCard.style.display = "none";
  }
})();
