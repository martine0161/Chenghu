async function loadRumorStats() {
  const statusEl = document.getElementById("stats-status");
  try {
    const res = await fetch("/api/stats");
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    document.getElementById("stat-total").textContent = data.total_matches ?? 0;
    document.getElementById("stat-full").textContent = data.victory_full_count ?? 0;
    document.getElementById("stat-bitter").textContent = data.victory_bitter_count ?? 0;
    document.getElementById("stat-tiger").textContent = data.tiger_born_count ?? 0;
    statusEl.textContent = "Conectado al registro en vivo.";
  } catch {
    statusEl.textContent = "Modo offline (API no conectada en esta vista previa).";
  }
}

loadRumorStats();
