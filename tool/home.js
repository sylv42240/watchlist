  // A phone doesn't see the notes of a version its store doesn't have yet
  // (versions.json: the version live on each store, from the start of its
  // rollout, refreshed hourly by .github/workflows/store-versions.yml).
  // Computers, unknown platforms or no file: every version. The newest one
  // shown gets the "latest version" tag, opened.
  (async () => {
    const ua = navigator.userAgent;
    const os = /Android/i.test(ua) ? "android"
      : /iPhone|iPad|iPod/.test(ua) || (/Macintosh/.test(ua) && navigator.maxTouchPoints > 1) ? "ios"
      : null;
    if (!os) return;
    let live;
    try {
      live = (await (await fetch("/versions.json", { cache: "no-store" })).json())[os];
    } catch { return; }
    if (!/^\d+(\.\d+)+$/.test(live || "")) return;
    const parts = (v) => v.split(".").map(Number);
    const newer = (a, b) => {
      const x = parts(a), y = parts(b);
      for (let i = 0; i < Math.max(x.length, y.length); i++) {
        if ((x[i] || 0) !== (y[i] || 0)) return (x[i] || 0) > (y[i] || 0);
      }
      return false;
    };
    const shown = [...document.querySelectorAll("#whats-new .release")].filter((release) => {
      const version = release.querySelector("h3")?.textContent.trim() || "";
      const hide = /^\d+(\.\d+)+$/.test(version) && newer(version, live);
      if (hide) release.style.display = "none";
      return !hide;
    });
    const latest = shown[0];
    const tag = document.querySelector("#whats-new .tag");
    if (latest && latest.tagName === "DETAILS" && tag) {
      latest.open = true;
      latest.querySelector("summary").appendChild(tag);
    }
  })();

  lucide.createIcons();
  // Opened on an anchor (the app's "What's new" opens #whats-new): the
  // browser jumped there before the logo, the icons and the fonts took their
  // room, and the section went further down. Back on it once all is laid out.
  if (location.hash) {
    const target = document.getElementById(location.hash.slice(1));
    addEventListener("load", () => document.fonts.ready.then(() =>
      target && target.scrollIntoView({ behavior: "instant" })));
  }
