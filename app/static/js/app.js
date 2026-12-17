/* CyberPhish Lab dashboard charts. Data is passed via JSON <script> blocks to
   stay compatible with the Content-Security-Policy (no inline executable JS). */
(function () {
  function readJSON(id) {
    var el = document.getElementById(id);
    if (!el) return null;
    try { return JSON.parse(el.textContent); } catch (e) { return null; }
  }

  function ready(fn) {
    if (document.readyState !== "loading") fn();
    else document.addEventListener("DOMContentLoaded", fn);
  }

  // Copy-to-clipboard for elements with [data-copy]
  ready(function () {
    document.addEventListener("click", function (ev) {
      var btn = ev.target.closest("[data-copy]");
      if (!btn) return;
      var text = btn.getAttribute("data-copy");
      var done = function () {
        var old = btn.textContent; btn.textContent = "Copied";
        setTimeout(function () { btn.textContent = old; }, 1200);
      };
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(done, done);
      } else {
        var t = document.createElement("textarea"); t.value = text;
        document.body.appendChild(t); t.select();
        try { document.execCommand("copy"); } catch (e) {}
        document.body.removeChild(t); done();
      }
    });
  });

  ready(function () {
    if (typeof Chart === "undefined") return;
    Chart.defaults.font.family = "'Segoe UI',system-ui,sans-serif";
    Chart.defaults.color = "#5b6b85";

    var funnel = readJSON("data-funnel");
    var funnelEl = document.getElementById("chart-funnel");
    if (funnel && funnelEl) {
      new Chart(funnelEl, {
        type: "bar",
        data: {
          labels: funnel.labels,
          datasets: [{
            label: "Participants",
            data: funnel.values,
            backgroundColor: ["#38bdf8", "#2dd4bf", "#34d399"],
            borderRadius: 6
          }]
        },
        options: {
          plugins: { legend: { display: false } },
          scales: { y: { beginAtZero: true, ticks: { precision: 0 } } },
          responsive: true, maintainAspectRatio: false
        }
      });
    }

    var trend = readJSON("data-trend");
    var trendEl = document.getElementById("chart-trend");
    if (trend && trendEl) {
      new Chart(trendEl, {
        type: "line",
        data: {
          labels: trend.labels,
          datasets: [{
            label: "Interactions",
            data: trend.values,
            borderColor: "#2dd4bf",
            backgroundColor: "rgba(45,212,191,.15)",
            fill: true, tension: .35, pointRadius: 2
          }]
        },
        options: {
          plugins: { legend: { display: false } },
          scales: { y: { beginAtZero: true, ticks: { precision: 0 } } },
          responsive: true, maintainAspectRatio: false
        }
      });
    }
  });
})();
