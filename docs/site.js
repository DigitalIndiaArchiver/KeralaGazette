// Kerala Gazette Archive — renders stats.json + year tables. No framework.
(function () {
  var REPO = "DigitalIndiaArchiver/KeralaGazette";

  function fetchJSON(url) {
    return fetch(url).then(function (r) { if (!r.ok) throw new Error(url); return r.json(); });
  }
  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function set(id, v) { var el = document.getElementById(id); if (el) el.textContent = v; }

  fetchJSON("stats.json").then(function (s) {
    set("stat-parts", s.totals.documents.toLocaleString("en-IN"));
    set("stat-docs", s.totals.documents.toLocaleString("en-IN"));
    set("stat-issues", s.totals.ordinary.toLocaleString("en-IN"));
    set("stat-extra", s.totals.extraordinary.toLocaleString("en-IN"));
    if (s.latest_ordinary) {
      set("stat-latest", "No. " + s.latest_ordinary.issue + " (" + s.latest_ordinary.last_date + ")");
    }
    set("stat-date", s.generated_at);

    var yt = document.getElementById("years-table");
    if (yt) {
      var rows = "";
      var years = {};
      s.ordinary_years.forEach(function (y) { years[y.year] = years[y.year] || {}; years[y.year].o = y; });
      s.extraordinary_years.forEach(function (y) { years[y.year] = years[y.year] || {}; years[y.year].e = y; });
      Object.keys(years).sort().forEach(function (y) {
        var o = years[y].o, e = years[y].e;
        rows += "<tr><td>" + y + "</td><td>" + (o ? o.documents.toLocaleString("en-IN") : "—") +
          "</td><td>" + (e ? e.documents.toLocaleString("en-IN") : "—") +
          "</td><td>" + (o ? o.first_date + " … " + o.last_date : "—") + "</td></tr>";
      });
      yt.innerHTML = "<table><thead><tr><th>Year</th><th>Weekly documents</th>" +
        "<th>Extraordinary</th><th>Weekly span</th></tr></thead><tbody>" + rows + "</tbody></table>";
    }

    var dl = document.getElementById("downloads-table");
    if (dl) {
      var d = "";
      function dlRow(label, path) {
        var url = "https://raw.githubusercontent.com/" + REPO + "/main/data/" + path;
        return "<tr><td>" + label + "</td><td class='mono'><a href='" + url + "'>" + path + "</a></td></tr>";
      }
      s.ordinary_years.forEach(function (y) { d += dlRow("Weekly " + y.year, "OrdinaryGazattes_" + y.year + ".csv"); });
      s.extraordinary_years.forEach(function (y) { d += dlRow("Extraordinary " + y.year, "ExtraOrdinaryGazattes_" + y.year + ".csv"); });
      dl.innerHTML = "<table><thead><tr><th>Dataset</th><th>File (raw.githubusercontent.com)</th></tr></thead><tbody>" + d + "</tbody></table>";
    }
  }).catch(function (e) { console.error(e); });
})();
