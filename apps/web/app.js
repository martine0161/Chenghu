const OUTCOME_LABELS = {
  victory_full: "Victoria Plena",
  victory_bitter: "Victoria Amarga",
  defeat_caught: "Derrota (Tigre 3/3)",
  defeat_timeout: "Derrota (Tiempo)",
};

function renderRecentMatches(matches) {
  const listEl = document.getElementById("recent-matches");
  if (!listEl) return;
  listEl.replaceChildren();
  if (!Array.isArray(matches) || matches.length === 0) {
    const empty = document.createElement("li");
    empty.className = "muted";
    empty.textContent = "Sin registros aún.";
    listEl.appendChild(empty);
    return;
  }
  for (const m of matches) {
    const li = document.createElement("li");
    const label = OUTCOME_LABELS[m.outcome] ?? m.outcome;
    const secs = typeof m.elapsed_sec === "number" ? `${m.elapsed_sec.toFixed(1)}s` : "-";
    li.textContent = `${m.player_alias} — ${label} · ${m.debunked_count}/3 verdades · ${m.belief_voices}/3 voces (${secs})`;
    listEl.appendChild(li);
  }
}

async function loadRumorStats() {
  const statusEl = document.getElementById("stats-status");
  try {
    const [statsRes, matchesRes] = await Promise.all([
      fetch("/api/stats"),
      fetch("/api/matches?limit=8"),
    ]);
    if (!statsRes.ok) throw new Error(`HTTP ${statsRes.status}`);
    const data = await statsRes.json();
    document.getElementById("stat-total").textContent = data.total_matches ?? 0;
    document.getElementById("stat-full").textContent = data.victory_full_count ?? 0;
    document.getElementById("stat-bitter").textContent = data.victory_bitter_count ?? 0;
    document.getElementById("stat-tiger").textContent = data.tiger_born_count ?? 0;
    if (matchesRes.ok) {
      renderRecentMatches(await matchesRes.json());
    }
    statusEl.textContent = "Conectado al registro en vivo.";
  } catch {
    statusEl.textContent = "Modo offline (API no conectada en esta vista previa).";
  }
}

loadRumorStats();
