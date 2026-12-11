const OUTCOME_LABELS = {
  victory_full: "Victoria Plena",
  victory_bitter: "Victoria Amarga",
  defeat_caught: "Derrota (Tigre 3/3)",
  defeat_timeout: "Derrota (Tiempo)",
};

function formatTime(seconds) {
  const whole = Math.round(seconds);
  return `${Math.floor(whole / 60)}:${String(whole % 60).padStart(2, "0")}`;
}

/** One row per player, keeping the first match of each in the given order. */
function onePerPlayer(matches) {
  const seen = new Map();
  for (const m of matches) {
    const key = m.player_alias.trim().toLowerCase();
    if (!seen.has(key)) seen.set(key, m);
  }
  return [...seen.values()];
}

function renderBoard(id, rows, describe) {
  const listEl = document.getElementById(id);
  if (!listEl || rows.length === 0) return;
  listEl.replaceChildren(
    ...rows.map((m) => {
      const li = document.createElement("li");
      const name = document.createElement("strong");
      name.textContent = m.player_alias;
      const detail = document.createElement("span");
      detail.textContent = describe(m);
      li.append(name, detail);
      return li;
    }),
  );
}

function renderBoards(matches) {
  // Full victories rank above bitter ones; then the fastest goes first.
  const winners = matches
    .filter((m) => m.outcome.startsWith("victory_"))
    .sort(
      (a, b) =>
        (a.outcome === "victory_full" ? 0 : 1) - (b.outcome === "victory_full" ? 0 : 1) ||
        a.elapsed_sec - b.elapsed_sec,
    );
  renderBoard("winners", onePerPlayer(winners), (m) =>
    m.outcome === "victory_full"
      ? `${formatTime(m.elapsed_sec)} · victoria plena`
      : `${formatTime(m.elapsed_sec)} · victoria amarga`,
  );
  const eaten = matches.filter((m) => m.outcome === "defeat_caught");
  renderBoard("eaten", onePerPlayer(eaten), (m) => `con ${m.debunked_count} de 3 verdades`);
}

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
    li.textContent = `${m.player_alias}: ${label}, ${m.debunked_count} de 3 verdades en ${formatTime(m.elapsed_sec)}`;
    listEl.appendChild(li);
  }
}

async function loadRumorStats() {
  const statusEl = document.getElementById("stats-status");
  try {
    const [statsRes, matchesRes] = await Promise.all([
      fetch("/api/stats"),
      fetch("/api/matches?limit=200"),
    ]);
    if (!statsRes.ok) throw new Error(`HTTP ${statsRes.status}`);
    const data = await statsRes.json();
    document.getElementById("stat-total").textContent = data.total_matches ?? 0;
    document.getElementById("stat-full").textContent = data.victory_full_count ?? 0;
    document.getElementById("stat-bitter").textContent = data.victory_bitter_count ?? 0;
    document.getElementById("stat-tiger").textContent = data.tiger_born_count ?? 0;
    if (matchesRes.ok) {
      const matches = await matchesRes.json();
      renderBoards(matches);
      renderRecentMatches(matches.slice(0, 8));
    }
    statusEl.textContent = "Conectado al registro en vivo.";
  } catch {
    statusEl.textContent = "Modo offline (API no conectada en esta vista previa).";
  }
}

loadRumorStats();
// New results show up while the class is playing.
// A hidden tab does not ask, to stay within the free limits of the server.
setInterval(() => {
  if (!document.hidden) loadRumorStats();
}, 30000);
document.addEventListener("visibilitychange", () => {
  if (!document.hidden) loadRumorStats();
});
