(function () {
  const colors = ["#b69cff", "#93e0c2", "#f0a0bf", "#f0c57b", "#8dc5ef", "#e6a87b", "#9dacce", "#d2a5e8"];

  function setupCanvas(canvas) {
    const rect = canvas.getBoundingClientRect();
    const ratio = window.devicePixelRatio || 1;
    canvas.width = Math.max(1, Math.round(rect.width * ratio));
    canvas.height = Math.max(1, Math.round(rect.height * ratio));
    const ctx = canvas.getContext("2d");
    ctx.scale(ratio, ratio);
    return { ctx, width: rect.width, height: rect.height };
  }

  function drawDonut(canvas, labels, values) {
    if (!canvas || !labels.length) return;
    const { ctx, width, height } = setupCanvas(canvas);
    const total = values.reduce((sum, value) => sum + value, 0);
    if (!total) return;
    const radius = Math.min(width, height) * 0.38;
    const thickness = Math.max(18, radius * 0.28);
    let start = -Math.PI / 2;
    values.forEach((value, index) => {
      const end = start + (value / total) * Math.PI * 2;
      ctx.beginPath();
      ctx.arc(width / 2, height / 2, radius, start, end);
      ctx.strokeStyle = colors[index % colors.length];
      ctx.lineWidth = thickness;
      ctx.lineCap = "butt";
      ctx.stroke();
      start = end;
    });
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillStyle = "#243348";
    ctx.font = "700 24px Vazirmatn, sans-serif";
    ctx.fillText(String(window.reportData.storedCount), width / 2, height / 2 - 5);
    ctx.fillStyle = "#48556a";
    ctx.font = "10px Vazirmatn, sans-serif";
    ctx.fillText("ذخیره‌شده", width / 2, height / 2 + 16);

    const legend = document.getElementById("genre-legend");
    if (legend) {
      legend.innerHTML = labels.map((label, index) => `<div class="legend-item"><span class="legend-swatch" style="background:${colors[index % colors.length]}"></span><span>${escapeHtml(label)} · ${values[index]}</span></div>`).join("");
    }
  }

  function drawBars(canvas, labels, values) {
    if (!canvas) return;
    const { ctx, width, height } = setupCanvas(canvas);
    if (!labels.length) return;
    const pad = { top: 18, right: 26, bottom: 35, left: 26 };
    const plotWidth = width - pad.left - pad.right;
    const plotHeight = height - pad.top - pad.bottom;
    const max = Math.max(1, ...values);
    const gap = Math.max(9, plotWidth * 0.035);
    const barWidth = Math.max(12, (plotWidth - gap * (labels.length - 1)) / labels.length);

    ctx.strokeStyle = "rgba(225,231,255,.09)";
    ctx.lineWidth = 1;
    for (let line = 0; line <= 3; line += 1) {
      const y = pad.top + (plotHeight / 3) * line;
      ctx.beginPath(); ctx.moveTo(pad.left, y); ctx.lineTo(width - pad.right, y); ctx.stroke();
    }
    labels.forEach((label, index) => {
      const x = pad.left + index * (barWidth + gap);
      const barHeight = values[index] ? Math.max(3, (values[index] / max) * (plotHeight - 8)) : 2;
      const y = pad.top + plotHeight - barHeight;
      const gradient = ctx.createLinearGradient(0, y, 0, y + barHeight);
      gradient.addColorStop(0, "#b69cff");
      gradient.addColorStop(1, "rgba(143,105,239,.42)");
      ctx.fillStyle = gradient;
      roundedRect(ctx, x, y, barWidth, barHeight, 6);
      ctx.fill();
      ctx.textAlign = "center";
      ctx.textBaseline = "top";
      ctx.fillStyle = "#48556a";
      ctx.font = "9px Vazirmatn, sans-serif";
      ctx.fillText(label, x + barWidth / 2, height - pad.bottom + 10, barWidth + gap);
      ctx.textBaseline = "bottom";
      ctx.fillStyle = "#243348";
      ctx.font = "10px Vazirmatn, sans-serif";
      ctx.fillText(String(values[index]), x + barWidth / 2, y - 4);
    });
  }

  function roundedRect(ctx, x, y, width, height, radius) {
    const r = Math.min(radius, width / 2, height / 2);
    ctx.beginPath();
    ctx.moveTo(x + r, y);
    ctx.arcTo(x + width, y, x + width, y + height, r);
    ctx.arcTo(x + width, y + height, x, y + height, r);
    ctx.arcTo(x, y + height, x, y, r);
    ctx.arcTo(x, y, x + width, y, r);
    ctx.closePath();
  }

  function escapeHtml(value) {
    return String(value).replace(/[&<>"']/g, (char) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[char]));
  }

  function renderReports() {
    const data = window.reportData;
    if (!data) return;
    drawDonut(document.getElementById("genre-chart"), data.genreLabels || [], data.genreValues || []);
    drawBars(document.getElementById("watch-chart"), data.monthLabels || [], data.monthValues || []);
  }

  document.addEventListener("DOMContentLoaded", renderReports);
  window.addEventListener("resize", () => {
    if (window.reportData) window.requestAnimationFrame(renderReports);
  });
})();
