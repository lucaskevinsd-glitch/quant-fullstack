const $ = (id) => document.getElementById(id);

async function api(path, opts) {
  const res = await fetch(path, opts);
  const data = await res.json();
  if (!res.ok || data.ok === false) throw new Error(data.error || res.statusText);
  return data;
}

function ticker() { return $("ticker").value.trim().toUpperCase() || "AAPL"; }
function period() { return $("period").value; }

function drawBars(bars) {
  const canvas = $("chart");
  const ctx = canvas.getContext("2d");
  const w = canvas.width;
  const h = canvas.height;
  ctx.clearRect(0, 0, w, h);
  if (!bars || !bars.length) return;
  const closes = bars.map((b) => b.close);
  const min = Math.min(...closes);
  const max = Math.max(...closes);
  const pad = (max - min) * 0.08 || 1;
  const yMin = min - pad;
  const yMax = max + pad;
  const xStep = w / Math.max(bars.length - 1, 1);
  const y = (v) => h - ((v - yMin) / (yMax - yMin)) * (h - 20) - 10;

  ctx.strokeStyle = "#5b8cff";
  ctx.lineWidth = 2;
  ctx.beginPath();
  bars.forEach((b, i) => {
    const x = i * xStep;
    const yy = y(b.close);
    if (i === 0) ctx.moveTo(x, yy);
    else ctx.lineTo(x, yy);
  });
  ctx.stroke();

  if (bars.some((b) => b.sma20 != null)) {
    ctx.strokeStyle = "#ffc857";
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    let started = false;
    bars.forEach((b, i) => {
      if (b.sma20 == null) return;
      const x = i * xStep;
      const yy = y(b.sma20);
      if (!started) { ctx.moveTo(x, yy); started = true; }
      else ctx.lineTo(x, yy);
    });
    ctx.stroke();
  }
}

function pretty(obj) {
  return JSON.stringify(obj, null, 2);
}

async function refreshHealth() {
  try {
    const h = await api("/api/health");
    $("health").textContent = `online · ${h.service}`;
    $("health").classList.add("ok");
  } catch {
    $("health").textContent = "offline";
    $("health").classList.remove("ok");
  }
}

async function analyze() {
  $("out").textContent = "Loading analyze…";
  const data = await api(`/api/analyze/${ticker()}?period=${period()}`);
  drawBars(data.bars);
  $("last").textContent = pretty(data.last);
  $("out").textContent = pretty({ stats: data.stats, rows: data.rows, profile: data.profile });
}

async function backtest() {
  $("out").textContent = "Running backtest…";
  const s = $("strategy").value;
  const data = await api(`/api/backtest/${ticker()}?period=${period()}&strategy=${s}`);
  $("out").textContent = pretty(data);
}

async function forecast() {
  $("out").textContent = "Forecasting…";
  const data = await api(`/api/forecast/${ticker()}?period=${period()}&horizon=5`);
  $("out").textContent = pretty(data);
}

async function ml() {
  $("out").textContent = "Scoring…";
  const data = await api(`/api/ml/${ticker()}?period=2y`);
  $("out").textContent = pretty(data);
}

async function portfolio() {
  $("out").textContent = "Optimizing portfolio…";
  const data = await api(`/api/portfolio?tickers=AAPL,MSFT,GOOGL&period=${period()}`);
  $("out").textContent = pretty(data);
}

async function paper() {
  const data = await api("/api/paper");
  $("paper").textContent = pretty(data);
}

async function order(side) {
  const qty = Number($("orderQty").value || 0);
  const data = await api("/api/paper/order", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ticker: ticker(), side, qty }),
  });
  $("paper").textContent = pretty(data);
}

async function resetPaper() {
  const data = await api("/api/paper/reset", { method: "POST", body: "{}" });
  $("paper").textContent = pretty(data);
}

$("btnAnalyze").onclick = () => analyze().catch((e) => ($("out").textContent = e.message));
$("btnBacktest").onclick = () => backtest().catch((e) => ($("out").textContent = e.message));
$("btnForecast").onclick = () => forecast().catch((e) => ($("out").textContent = e.message));
$("btnMl").onclick = () => ml().catch((e) => ($("out").textContent = e.message));
$("btnPortfolio").onclick = () => portfolio().catch((e) => ($("out").textContent = e.message));
$("btnPaper").onclick = () => paper().catch((e) => ($("paper").textContent = e.message));
$("btnBuy").onclick = () => order("buy").catch((e) => ($("paper").textContent = e.message));
$("btnSell").onclick = () => order("sell").catch((e) => ($("paper").textContent = e.message));
$("btnReset").onclick = () => resetPaper().catch((e) => ($("paper").textContent = e.message));

refreshHealth();
analyze().catch((e) => ($("out").textContent = e.message));
paper().catch(() => {});
