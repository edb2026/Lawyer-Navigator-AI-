/* Smart Lawyer Navigator: a tiny visit counter. No cookies and nothing about the visitor is sent:
 * only "one more view of this page group today". Counts live at abacus.jasoncameron.dev (free, no account).
 * Runs only on smartlawyernavigator.com; the owner's own device can opt out from the stats page. */
(function () {
  if (location.hostname !== "smartlawyernavigator.com") return;
  try { if (localStorage.getItem("sln-nocount") === "1") return; } catch (e) {}
  // search engines, link previews and automated browsers (including our own site checks) are not visitors
  try { if (navigator.webdriver || /bot|crawl|spider|slurp|headless|lighthouse|preview|facebookexternalhit|embedly|quora link/i.test(navigator.userAgent || "")) return; } catch (e) {}
  var NS = "smartlawyernavigator.com", API = "https://abacus.jasoncameron.dev/hit/" + NS + "/";
  function nyDate() { return new Date().toLocaleDateString("en-CA", { timeZone: "America/New_York" }); }   // YYYY-MM-DD
  function isoWeek(ds) { var d = new Date(ds + "T12:00:00Z"), day = (d.getUTCDay() + 6) % 7; d.setUTCDate(d.getUTCDate() - day + 3);
    var y = d.getUTCFullYear(), w = 1 + Math.round(((d - Date.UTC(y, 0, 4)) / 864e5 - 3 + ((new Date(Date.UTC(y, 0, 4)).getUTCDay() + 6) % 7)) / 7); return y + "-w" + (w < 10 ? "0" : "") + w; }
  function hit(key) { try { fetch(API + key, { mode: "cors", cache: "no-store", keepalive: true }).catch(function () {}); } catch (e) {} }
  function group() {
    var p = location.pathname.split("/").filter(Boolean);
    if (p[0] === "stats") return null;
    if (p[0] === "demo" || !p.length) {
      var h = (location.hash || "#home").slice(1).split(/[-?/]/)[0] || "home";
      if (h === "a") h = "profile"; if (!/^[a-z]{2,20}$/.test(h)) h = "home";
      return "app-" + h;
    }
    if (p[1] === "immigration-news") return "news-pages";
    if (p.length === 1) return "city-hub";
    return "city-" + p[1];
  }
  var last = "";
  function count() {
    var g = group(); if (!g) return;
    var key = g + "|" + location.pathname + location.hash; if (key === last) return; last = key;
    var d = nyDate(), w = isoWeek(d);
    hit("v-" + d); hit("p-" + w + "-" + g);
    try { if (localStorage.getItem("sln-seen") !== d) { localStorage.setItem("sln-seen", d); hit("u-" + d); } } catch (e) {}
  }
  count();
  addEventListener("hashchange", count);
})();
