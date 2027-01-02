/* Smart Lawyer Navigator: a tiny visit counter. No cookies and nothing about the visitor is sent:
 * only "one more view of this page group today". Counts live at abacus.jasoncameron.dev (free, no account).
 * Runs only on smartlawyernavigator.com; the owner's own device can opt out from the stats page. */
(function () {
  if (location.hostname !== "smartlawyernavigator.com") return;
  // ?ignore=1 on any page stops counting this browser (owner, our own checks); ?count=1 counts it again
  try { var qs = new URLSearchParams(location.search);
    if (qs.get("ignore") === "1") { localStorage.setItem("sln-nocount", "1"); localStorage.removeItem("sln-countme"); }
    if (qs.get("count") === "1") { localStorage.removeItem("sln-nocount"); localStorage.setItem("sln-countme", "1"); }
  } catch (e) {}
  try { if (localStorage.getItem("sln-nocount") === "1") return; } catch (e) {}
  // search engines, link previews and automated browsers (including our own site checks) are not visitors
  try { var ua = navigator.userAgent || "";
    if (navigator.webdriver || /bot|crawl|spider|slurp|headless|lighthouse|preview|facebookexternalhit|embedly|quora link|skypeuri|iframely|vkshare|inspectiontool|mediapartners|adsbot|google-read-aloud|python|curl|wget|go-http|node-fetch|axios|okhttp|java\/|scrapy|phantom|puppeteer|playwright|selenium|electron|dataprovider|semrush|ahrefs|bytespider|petalbot|gptbot|claude|perplexity|ccbot/i.test(ua)) return;
    if (!navigator.languages || !navigator.languages.length || !screen.width || !screen.height) return;   // headless and scripted browsers
  } catch (e) {}
  var NS = "smartlawyernavigator.com", API = "https://abacus.jasoncameron.dev/hit/" + NS + "/";
  function nyDate() { return new Date().toLocaleDateString("en-CA", { timeZone: "America/Los_Angeles" }); }   // YYYY-MM-DD, owner's time (Pacific) since 2027-01-02; older days are New York days
  function isoWeek(ds) { var d = new Date(ds + "T12:00:00Z"), day = (d.getUTCDay() + 6) % 7; d.setUTCDate(d.getUTCDate() - day + 3);
    var y = d.getUTCFullYear(), w = 1 + Math.round(((d - Date.UTC(y, 0, 4)) / 864e5 - 3 + ((new Date(Date.UTC(y, 0, 4)).getUTCDay() + 6) % 7)) / 7); return y + "-w" + (w < 10 ? "0" : "") + w; }
  function hit(key) { try { fetch(API + key, { mode: "cors", cache: "no-store", keepalive: true }).catch(function () {}); } catch (e) {} }
  function group() {
    var p = location.pathname.split("/").filter(Boolean);
    if (p[0] === "stats") return null;
    if (p[0] === "demo" || !p.length) {
      var h = (location.hash || "#home").slice(1).split(/[-?/]/)[0] || "home";
      if (h === "a") h = "profile"; if (!/^[a-z0-9]{2,20}$/.test(h)) h = "home";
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
  // where the visit came from: once per visit (browser tab session), only the kind of site, never the full address
  function source() {
    var u = ""; try { u = (new URLSearchParams(location.search).get("utm_source") || "").toLowerCase(); } catch (e) {}
    var h = ""; try { h = document.referrer ? new URL(document.referrer).hostname.toLowerCase().replace(/^www\./, "") : ""; } catch (e) {}
    if (h === "smartlawyernavigator.com" || /\.github\.io$/.test(h)) return null;   // moving inside the site
    var t = u || h;
    if (!t) return "direct";
    var map = [["google", /google\./], ["bing", /bing\.com|^bing$/], ["chatgpt", /chatgpt|openai/], ["perplexity", /perplexity/], ["claude", /claude\.ai|^claude$/],
      ["gemini", /gemini/], ["copilot", /copilot/], ["yahoo", /yahoo/], ["duckduckgo", /duckduckgo/], ["yandex", /yandex/],
      ["facebook", /facebook|^fb$|fb\.com/], ["instagram", /instagram/], ["telegram", /telegram|^t\.me$/], ["whatsapp", /whatsapp/],
      ["x", /^t\.co$|twitter|^x\.com$|^x$/], ["linkedin", /linkedin|lnkd/], ["reddit", /reddit/], ["youtube", /youtube|youtu\.be/], ["tiktok", /tiktok/]];
    for (var i = 0; i < map.length; i++) if (map[i][1].test(t)) return map[i][0];
    return "other";
  }
  // count only a page that a person actually sees: visible for 2 seconds (not prerendered, not a background preview)
  function start() {
    try { if (localStorage.getItem("sln-nocount") === "1") return; } catch (e) {}
    try { if (!sessionStorage.getItem("sln-src")) { var s0 = source(); sessionStorage.setItem("sln-src", "1"); if (s0) hit("s-" + isoWeek(nyDate()) + "-" + s0); } } catch (e) {}
    count();
    // the app moves between screens with history.pushState, which fires no "hashchange", so also look for a new address
    addEventListener("hashchange", count); addEventListener("popstate", count); setInterval(count, 1000);
  }
  // pop-up windows and panels on the home screen that do not change the address (About, Ultimate Access, ...)
  window.slnPop = function (name) {
    try { if (localStorage.getItem("sln-nocount") === "1") return; } catch (e) {}
    if (!/^[a-z0-9]{2,20}$/.test(name || "")) return;
    var d = nyDate(); hit("v-" + d); hit("p-" + isoWeek(d) + "-pop-" + name);
  };
  var started = false;
  function arm() { if (started || document.visibilityState !== "visible") return; setTimeout(function () { if (!started && document.visibilityState === "visible") { started = true; start(); } }, 2000); }
  arm(); document.addEventListener("visibilitychange", arm);
})();
