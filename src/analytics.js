window.dataLayer = window.dataLayer || [];
function gtag() { dataLayer.push(arguments); }
(function () {
  var ID = "__GA_ID__", apps = __APPS__, T = __TEXT__, KEY = "analytics-consent";
  // Visitors in Europe (judged by time zone) are asked first: nothing is loaded from Google until they accept.
  var zone = "";
  try { zone = Intl.DateTimeFormat().resolvedOptions().timeZone || ""; } catch (e) {}
  var ask = !zone || /^(Europe\/|Arctic\/|Atlantic\/(Azores|Canary|Faeroe|Faroe|Madeira|Reykjavik)|Asia\/(Nicosia|Famagusta)|Africa\/Ceuta|America\/(Cayenne|Guadeloupe|Martinique|Marigot)|Indian\/(Reunion|Mayotte))/.test(zone);
  var on = false, loaded = false, banner;

  function saved() { try { return localStorage.getItem(KEY); } catch (e) { return null; } }
  function save(v) { try { localStorage.setItem(KEY, v); } catch (e) {} }

  function start() {
    on = true;
    window["ga-disable-" + ID] = false;
    if (loaded) return;
    loaded = true;
    gtag("consent", "default", { ad_storage: "denied", ad_user_data: "denied", ad_personalization: "denied", analytics_storage: "granted" });
    gtag("js", new Date());
    gtag("config", ID);
    var s = document.createElement("script");
    s.async = true;
    s.src = "https://www.googletagmanager.com/gtag/js?id=" + ID;
    document.head.appendChild(s);
  }

  function stop() {
    on = false;
    window["ga-disable-" + ID] = true;
    document.cookie.split(";").forEach(function (c) {
      var name = c.split("=")[0].trim();
      if (!/^_ga/.test(name)) return;
      ["", "; domain=" + location.hostname, "; domain=." + location.hostname].forEach(function (d) {
        document.cookie = name + "=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/" + d;
      });
    });
  }

  function el(tag, text, css) {
    var n = document.createElement(tag);
    n.textContent = text;
    n.style.cssText = css;
    return n;
  }

  function choose(v) {
    save(v);
    if (v === "yes") start(); else stop();
    banner.remove();
    banner = null;
  }

  function show() {
    if (banner) return;
    var button = "font:inherit;font-weight:600;cursor:pointer;padding:8px 18px;border-radius:999px;border:1px solid var(--accent);background:var(--card);color:var(--accent)";
    banner = el("section", "", "position:fixed;inset:auto 0 0 0;z-index:9;background:var(--card);color:var(--text);border-top:1px solid var(--line);padding:14px 16px;font-size:.92em;box-shadow:0 -2px 12px rgba(0,0,0,.12)");
    banner.setAttribute("role", "region");
    banner.setAttribute("aria-label", T.settings);
    var box = el("div", "", "max-width:720px;margin:0 auto");
    var p = el("p", T.text + " ", "margin:0 0 10px");
    var more = el("a", T.more, "color:var(--accent)");
    more.href = "https://policies.google.com/technologies/partner-sites";
    more.rel = "noopener";
    p.appendChild(more);
    var row = el("div", "", "display:flex;flex-wrap:wrap;gap:10px");
    [["no", T.decline], ["yes", T.accept]].forEach(function (c) {
      var b = el("button", c[1], button);
      b.type = "button";
      b.onclick = function () { choose(c[0]); };
      row.appendChild(b);
    });
    box.appendChild(p);
    box.appendChild(row);
    banner.appendChild(box);
    document.body.appendChild(banner);
  }

  if (!ask || saved() === "yes") start();
  if (ask) document.addEventListener("DOMContentLoaded", function () {
    var footer = document.querySelector("footer");
    var b = el("button", T.settings, "font:inherit;background:none;border:0;padding:0;margin-inline-start:.6em;color:var(--accent);text-decoration:underline;cursor:pointer");
    b.type = "button";
    b.onclick = show;
    if (footer) footer.appendChild(b);
    if (!saved()) show();
  });

  function track(e) {
    if (!on || (e.type === "auxclick" && e.button !== 1)) return;
    var a = e.target.closest && e.target.closest('a[href*="play.google.com"]');
    if (!a) return;
    var app = apps[new URL(a.href).searchParams.get("id")];
    if (!app) return;
    var first = location.pathname.split("/")[1];
    gtag("event", "play_click", {
      app: app,
      lang: first && first.indexOf(".") < 0 ? first : "root",
      page_path: location.pathname
    });
  }
  document.addEventListener("click", track);
  document.addEventListener("auxclick", track);
})();
