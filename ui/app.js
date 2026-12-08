const state = { nodes: [], selected: null, status: null, busy: false };
const $ = (id) => document.getElementById(id);

async function api(path, options = {}) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);
  return data;
}

let toastTimer;
function toast(message, error = false) {
  const el = $("toast");
  el.textContent = message;
  el.className = `toast show${error ? " error" : ""}`;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => (el.className = "toast"), 3200);
}

function renderNodes() {
  const query = $("search").value.trim().toLowerCase();
  const list = $("serverList");
  list.innerHTML = "";
  const nodes = state.nodes.filter(
    (n) => !query || n.name.toLowerCase().includes(query) || n.country.toLowerCase().includes(query)
  );
  for (const node of nodes) {
    const btn = document.createElement("button");
    btn.className = "server";
    if (node.id === state.selected) btn.classList.add("selected");
    if (state.status?.connected && state.status.node === node.id) btn.classList.add("active");
    btn.innerHTML = `<span class="flag">${node.flag || "🌐"}</span>
      <span class="server-name">${node.name}</span>
      <span class="server-code">${state.status?.connected && state.status.node === node.id ? "● ACTIVE" : node.country}</span>`;
    btn.onclick = () => {
      state.selected = node.id;
      renderNodes();
      updateMeta();
    };
    list.appendChild(btn);
  }
  $("nodeCount").textContent = `${state.nodes.length} locations`;
}

function updateMeta() {
  const node = state.nodes.find((n) => n.id === state.selected);
  const btn = $("connectBtn");
  if (state.status?.connected) {
    btn.classList.add("on");
    btn.querySelector(".label").textContent = "DISCONNECT";
    $("connectMeta").textContent = `Connected to ${node?.name || state.status.country}`;
  } else {
    btn.classList.remove("on");
    btn.querySelector(".label").textContent = "CONNECT";
    $("connectMeta").textContent = node ? `${node.name} selected` : "Select a country, then connect";
  }
}

function updateStatus() {
  const s = state.status || {};
  $("statusPill").classList.toggle("on", !!s.connected);
  $("statusText").textContent = s.connected ? `Connected · ${s.country}` : "Disconnected";
  $("socksAddr").textContent = s.socks || "127.0.0.1:1080";
  $("httpAddr").textContent = s.http || "127.0.0.1:1081";
  renderNodes();
  updateMeta();
}

async function refresh() {
  try {
    state.status = await api("/api/status");
    updateStatus();
  } catch (err) {
    toast(err.message, true);
  }
}

$("connectBtn").onclick = async () => {
  if (state.busy) return;
  state.busy = true;
  $("connectBtn").disabled = true;
  try {
    if (state.status?.connected) {
      await api("/api/disconnect", { method: "POST", body: "{}" });
      toast("Disconnected");
    } else {
      if (!state.selected) throw new Error("Select a country first");
      await api("/api/connect", {
        method: "POST",
        body: JSON.stringify({ id: state.selected }),
      });
      toast("Connected");
    }
    await refresh();
  } catch (err) {
    toast(err.message, true);
  } finally {
    state.busy = false;
    $("connectBtn").disabled = false;
  }
};

$("sysProxy").onchange = async (event) => {
  try {
    const result = await api("/api/system-proxy", {
      method: "POST",
      body: JSON.stringify({ enabled: event.target.checked }),
    });
    toast(result.ok ? "System proxy updated" : "System proxy not supported here", !result.ok);
  } catch (err) {
    toast(err.message, true);
  }
};

$("search").oninput = renderNodes;
document.querySelectorAll(".nav-item").forEach((item) => {
  item.onclick = () => {
    document.querySelectorAll(".nav-item").forEach((n) => n.classList.remove("active"));
    item.classList.add("active");
    if (item.dataset.view === "countries") $("search").focus();
  };
});

(async function init() {
  try {
    state.nodes = await api("/api/nodes");
    state.selected = state.nodes[0]?.id || null;
    await refresh();
  } catch (err) {
    toast(err.message, true);
  }
  setInterval(refresh, 3000);
})();
