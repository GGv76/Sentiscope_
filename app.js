/* app.js – SentiScope Frontend Logic */

const API = "http://localhost:5000/api";

// ── Chart instances (kept so they can be destroyed on re-search) ─────────────
let pieChartInst = null, barChartInst = null, lineChartInst = null, wordChartInst = null;

// ── Chart defaults ───────────────────────────────────────────────────────────
Chart.defaults.color = "#4a6280";
Chart.defaults.borderColor = "#1a2f50";
Chart.defaults.font.family = "'Segoe UI', system-ui, sans-serif";

// ── DOM refs ─────────────────────────────────────────────────────────────────
const form        = document.getElementById("searchForm");
const input       = document.getElementById("searchInput");
const btn         = document.getElementById("searchBtn");
const statusMsg   = document.getElementById("statusMsg");
const errorMsg    = document.getElementById("errorMsg");
const dashboard   = document.getElementById("dashboard");
const recentWrap  = document.getElementById("recentWrap");
const recentList  = document.getElementById("recentList");

// ── Utility ──────────────────────────────────────────────────────────────────
function show(el)  { el.classList.remove("hidden"); }
function hide(el)  { el.classList.add("hidden"); }
function setStatus(msg) { statusMsg.textContent = msg; show(statusMsg); }
function clearStatus()  { hide(statusMsg); statusMsg.textContent = ""; }
function setError(msg)  { errorMsg.textContent  = "⚠ " + msg; show(errorMsg); }
function clearError()   { hide(errorMsg);  errorMsg.textContent  = ""; }

// ── Sliders ───────────────────────────────────────────────────────────────────
const amazonSlider   = document.getElementById("amazonCount");
const flipkartSlider = document.getElementById("flipkartCount");
const amazonVal      = document.getElementById("amazonVal");
const flipkartVal    = document.getElementById("flipkartVal");
const totalCount     = document.getElementById("totalCount");

function updateSliderLabels() {
  amazonVal.textContent   = amazonSlider.value;
  flipkartVal.textContent = flipkartSlider.value;
  totalCount.textContent  = +amazonSlider.value + +flipkartSlider.value;
}
amazonSlider.addEventListener("input",   updateSliderLabels);
flipkartSlider.addEventListener("input", updateSliderLabels);

// ── Search handler ────────────────────────────────────────────────────────────
form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const product = input.value.trim();
  if (!product) return;

  btn.disabled = true;
  btn.textContent = "ANALYZING…";
  clearError();
  hide(dashboard);
  setStatus("🔍 Scraping reviews from Amazon & Flipkart…");

  try {
    const res  = await fetch(`${API}/search`, {
      method:  "POST",
      headers: { "Content-Type": "application/json" },
      body:    JSON.stringify({
        product,
        amazon_count:   +amazonSlider.value,
        flipkart_count: +flipkartSlider.value,
      })
    });
    const data = await res.json();

    if (!res.ok) throw new Error(data.error || "Unknown server error");

    clearStatus();
    renderDashboard(data);
    loadRecentProducts();
  } catch (err) {
    clearStatus();
    setError(err.message || "Could not connect to backend. Make sure Flask is running on port 5000.");
  } finally {
    btn.disabled = false;
    btn.textContent = "ANALYZE";
  }
});

// ── Render everything ─────────────────────────────────────────────────────────
function renderDashboard({ product, reviews, stats }) {
  // Title & summary
  document.getElementById("productTitle").textContent = `📦 ${product}`;
  document.getElementById("productSummary").textContent =
    `${stats.total} reviews analyzed · Avg rating ${stats.avg_rating}★ · VADER score ${stats.avg_score}`;

  // KPIs
  document.getElementById("kv-total").textContent  = stats.total;
  document.getElementById("kv-pos").textContent    = stats.positive;
  document.getElementById("kv-neg").textContent    = stats.negative;
  document.getElementById("kv-neu").textContent    = stats.neutral;
  document.getElementById("kv-rating").textContent = `${stats.avg_rating}★`;
  document.getElementById("kv-score").textContent  = stats.avg_score;

  // Charts
  renderPieChart(stats);
  renderBarChart(reviews);
  renderLineChart(stats.trend);
  renderWordChart(stats.word_freq);
  renderWordCloud(stats.word_freq);

  // Reviews table
  renderReviews(reviews);

  // Filter buttons
  document.querySelectorAll(".filter-btn").forEach(btn => {
    btn.onclick = () => {
      document.querySelectorAll(".filter-btn").forEach(b => b.classList.remove("active"));
      btn.classList.add("active");
      const f = btn.dataset.filter;
      const filtered = f === "all" ? reviews : reviews.filter(r => r.sentiment === f);
      renderReviews(filtered);
    };
  });

  show(dashboard);
  dashboard.scrollIntoView({ behavior: "smooth", block: "start" });
}

// ── Charts ───────────────────────────────────────────────────────────────────
function destroyChart(inst) { if (inst) inst.destroy(); }

function renderPieChart(stats) {
  destroyChart(pieChartInst);
  pieChartInst = new Chart(document.getElementById("pieChart"), {
    type: "doughnut",
    data: {
      labels:   ["Positive", "Negative", "Neutral"],
      datasets: [{
        data:            [stats.positive, stats.negative, stats.neutral],
        backgroundColor: ["#10d9a8", "#f43f5e", "#a78bfa"],
        borderColor:     "#0a1628",
        borderWidth:     3,
        hoverOffset:     6
      }]
    },
    options: {
      plugins: {
        legend: { position: "bottom", labels: { padding: 16, font: { size: 11 } } }
      },
      cutout: "60%"
    }
  });
}

function renderBarChart(reviews) {
  destroyChart(barChartInst);
  const counts = [1,2,3,4,5].map(n => reviews.filter(r => r.rating === n).length);
  barChartInst = new Chart(document.getElementById("barChart"), {
    type: "bar",
    data: {
      labels:   ["1★","2★","3★","4★","5★"],
      datasets: [{
        label: "Reviews",
        data:  counts,
        backgroundColor: ["#f43f5e","#f97316","#f59e0b","#84cc16","#10d9a8"],
        borderRadius: 5
      }]
    },
    options: {
      plugins: { legend: { display: false } },
      scales: {
        x: { grid: { color: "#1a2f50" } },
        y: { grid: { color: "#1a2f50" }, ticks: { stepSize: 1 } }
      }
    }
  });
}

function renderLineChart(trend) {
  destroyChart(lineChartInst);
  lineChartInst = new Chart(document.getElementById("lineChart"), {
    type: "line",
    data: {
      labels:   trend.map(t => t.month),
      datasets: [
        { label:"Positive", data: trend.map(t=>t.positive), borderColor:"#10d9a8", backgroundColor:"#10d9a811", fill:true, tension:.35, pointRadius:4 },
        { label:"Negative", data: trend.map(t=>t.negative), borderColor:"#f43f5e", backgroundColor:"#f43f5e11", fill:true, tension:.35, pointRadius:4 },
        { label:"Neutral",  data: trend.map(t=>t.neutral),  borderColor:"#a78bfa", backgroundColor:"#a78bfa11", fill:true, tension:.35, pointRadius:4 },
      ]
    },
    options: {
      plugins: { legend: { position:"top", labels:{ font:{ size:11 }, padding:14 } } },
      scales: {
        x: { grid:{ color:"#1a2f50" } },
        y: { grid:{ color:"#1a2f50" }, ticks:{ stepSize:1 } }
      }
    }
  });
}

function renderWordChart(wordFreq) {
  destroyChart(wordChartInst);
  const top = wordFreq.slice(0, 10);
  wordChartInst = new Chart(document.getElementById("wordChart"), {
    type: "bar",
    data: {
      labels:   top.map(w => w.word),
      datasets: [{
        label: "Occurrences",
        data:  top.map(w => w.count),
        backgroundColor: "#a78bfa",
        borderRadius: 4
      }]
    },
    options: {
      indexAxis: "y",
      plugins: { legend:{ display:false } },
      scales: {
        x: { grid:{ color:"#1a2f50" } },
        y: { grid:{ display:false }, ticks:{ font:{ size:11 } } }
      }
    }
  });
}

function renderWordCloud(wordFreq) {
  const container = document.getElementById("wordCloud");
  container.innerHTML = "";
  const colors = ["#10d9a8","#3b82f6","#a78bfa","#f59e0b","#f43f5e","#34d399","#60a5fa"];
  const max = wordFreq[0]?.count || 1;
  wordFreq.slice(0, 14).forEach((w, i) => {
    const span = document.createElement("span");
    span.className = "cloud-word";
    span.textContent = w.word;
    const ratio = w.count / max;
    span.style.fontSize   = (12 + ratio * 18) + "px";
    span.style.color      = colors[i % colors.length];
    span.style.opacity    = 0.4 + ratio * 0.6;
    container.appendChild(span);
  });
}

// ── Reviews ──────────────────────────────────────────────────────────────────
function renderReviews(reviews) {
  const grid = document.getElementById("reviewsGrid");
  grid.innerHTML = "";

  if (!reviews.length) {
    grid.innerHTML = `<p style="color:var(--muted);font-size:12px;grid-column:1/-1">No reviews in this category.</p>`;
    return;
  }

  reviews.forEach(r => {
    const card = document.createElement("div");
    card.className = "review-card";

    const stars = [1,2,3,4,5].map(i =>
      `<span style="color:${i <= r.rating ? "#f59e0b" : "#1e3a5f"}">★</span>`
    ).join("");

    const pBadge = r.platform === "Amazon"
      ? `<span class="platform-badge amazon">Amazon</span>`
      : `<span class="platform-badge flipkart">Flipkart</span>`;

    const sBadge = `<span class="sentiment-badge badge-${r.sentiment}">${
      r.sentiment === "positive" ? "↑" : r.sentiment === "negative" ? "↓" : "→"
    } ${r.sentiment}</span>`;

    const keywords = (r.keywords || []).map(k => `<span class="kw-tag">${k}</span>`).join("");

    const scoreColor = r.score >= 0 ? "#10d9a8" : "#f43f5e";
    const scoreWidth = Math.abs(r.score) * 100;

    card.innerHTML = `
      <div class="rv-top">
        <div>
          <div class="rv-author">${escHtml(r.author)}</div>
          <div class="rv-meta">
            <div class="stars">${stars}</div>
            ${pBadge}
          </div>
        </div>
        ${sBadge}
      </div>
      <p class="rv-text">${escHtml(r.text)}</p>
      <div class="rv-footer">
        <div class="rv-keywords">${keywords}</div>
        <div class="rv-date">${r.date}</div>
      </div>
      <div class="score-bar">
        <div class="score-fill" style="width:${scoreWidth}%;background:${scoreColor}"></div>
      </div>
    `;
    grid.appendChild(card);
  });
}

function escHtml(str) {
  return String(str)
    .replace(/&/g,"&amp;")
    .replace(/</g,"&lt;")
    .replace(/>/g,"&gt;")
    .replace(/"/g,"&quot;");
}

// ── Recent searches ───────────────────────────────────────────────────────────
async function loadRecentProducts() {
  try {
    const res  = await fetch(`${API}/products`);
    const data = await res.json();
    if (!data.products?.length) return;

    recentList.innerHTML = "";
    data.products.slice(0, 6).forEach(p => {
      const chip = document.createElement("div");
      chip.className = "recent-chip";
      chip.textContent = p.name;
      chip.onclick = () => {
        input.value = p.name;
        form.dispatchEvent(new Event("submit"));
      };
      recentList.appendChild(chip);
    });
    show(recentWrap);
  } catch {
    // backend not ready yet, ignore
  }
}

// ── Init ──────────────────────────────────────────────────────────────────────
loadRecentProducts();
