const gridEl = document.getElementById("coffeeGrid");
const leaderboardEl = document.getElementById("leaderboardList");
const searchInput = document.getElementById("searchInput");
const originFilter = document.getElementById("originFilter");
const roastFilter = document.getElementById("roastFilter");
const sortSelect = document.getElementById("sortSelect");

async function fetchCoffees() {
  const params = new URLSearchParams({
    q: searchInput.value,
    origin: originFilter.value,
    roast: roastFilter.value,
    sort: sortSelect.value,
  });

  const res = await fetch(`/api/coffees?${params.toString()}`);
  const data = await res.json();
  renderGrid(data.coffees || []);
}

async function fetchLeaderboard() {
  const res = await fetch("/api/leaderboard");
  const data = await res.json();
  renderLeaderboard(data.leaderboard || []);
}

function renderGrid(coffees) {
  if (!coffees.length) {
    gridEl.innerHTML = `<p style="color:#b8a698;">No matching coffee blends found.</p>`;
    return;
  }

  gridEl.innerHTML = coffees
    .map(
      (c) => `
      <article class="card" id="card-${c.id}">
        <div>
          <h3 style="margin: 0 0 8px; font-size: 1.05rem;">${c.name}</h3>
          <span class="badge">${c.origin}</span>
          <span class="badge">${c.roast}</span>
        </div>
        <div class="stats">
          <span>Rating: <strong id="rating-${c.id}">${Number(c.rating).toFixed(1)}</strong> / 5</span>
          <span>Votes: <strong id="votes-${c.id}">${c.votes}</strong></span>
        </div>
        <button onclick="castVote(${c.id})">+ Vote Blend</button>
      </article>
    `
    )
    .join("");
}

function renderLeaderboard(items) {
  leaderboardEl.innerHTML = items
    .map(
      (item, idx) => `
      <div class="lb-item">
        <div>
          <strong>#${idx + 1} ${item.name}</strong>
          <div style="font-size: 0.78rem; color: #b8a698;">${item.origin} · ${item.roast} · ★ ${Number(item.rating).toFixed(1)}</div>
        </div>
        <strong>${item.votes} votes</strong>
      </div>
    `
    )
    .join("");
}

async function castVote(coffeeId) {
  const res = await fetch(`/api/coffees/${coffeeId}/vote`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ score: 5.0 }),
  });

  if (!res.ok) return;
  const data = await res.json();

  const votesSpan = document.getElementById(`votes-${coffeeId}`);
  const ratingSpan = document.getElementById(`rating-${coffeeId}`);
  if (votesSpan) votesSpan.textContent = data.coffee.votes;
  if (ratingSpan) ratingSpan.textContent = Number(data.coffee.rating).toFixed(1);

  renderLeaderboard(data.leaderboard || []);
}

searchInput.addEventListener("input", fetchCoffees);
originFilter.addEventListener("change", fetchCoffees);
roastFilter.addEventListener("change", fetchCoffees);
sortSelect.addEventListener("change", fetchCoffees);

fetchCoffees();
fetchLeaderboard();