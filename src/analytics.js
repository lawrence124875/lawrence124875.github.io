window.dataLayer = window.dataLayer || [];
function gtag() { dataLayer.push(arguments); }
gtag("js", new Date());
gtag("config", "__GA_ID__");
(function () {
  var apps = __APPS__;
  function track(e) {
    if (e.type === "auxclick" && e.button !== 1) return;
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
