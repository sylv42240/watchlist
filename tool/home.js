  // Theme switch (nav): the head script set the theme before the first paint.
  const root = document.documentElement;
  document.querySelector(".theme")?.addEventListener("click", () => {
    const theme = root.dataset.theme === "light" ? "dark" : "light";
    root.dataset.theme = theme;
    try { localStorage.setItem("theme", theme); } catch {}
    document.querySelector('meta[name="theme-color"]').content = theme === "light" ? "#F7F5F1" : "#20202B";
  });

  // Bento: the tiles answer like the app. Without script they show their
  // starting state (8.5, 12 days, 3 of 6 episodes).
  const rate = document.getElementById("rate");
  if (rate) {
    const out = document.getElementById("rate-out");
    const tile = rate.closest(".tile");
    const format = new Intl.NumberFormat(root.lang, { maximumFractionDigits: 1 });
    // The app's rate scale stops (design_system.md): bad, low, fair, good.
    const show = (value) => {
      const level = value < 4.5 ? "bad" : value < 7 ? "low" : value < 9 ? "fair" : "good";
      out.textContent = format.format(value);
      // A small bounce each time the rate changes, a bigger one on a new level.
      out.classList.remove("tick", "pop");
      void out.offsetWidth;
      out.classList.add(level === tile.dataset.level ? "tick" : "pop");
      tile.dataset.level = level;
    };
    rate.addEventListener("input", () => show(Number(rate.value)));
    // Scrolled into view, the rate climbs from 0 to 8.5 with the scroll, then
    // stays: the slider is the visitor's as soon as they touch it.
    const still = matchMedia("(prefers-reduced-motion: reduce)");
    let touched = false, frame = 0, last = 8.5;
    const follow = () => {
      frame = 0;
      if (touched || still.matches) return;
      const box = tile.getBoundingClientRect();
      const progress = Math.min(1, Math.max(0, (innerHeight - box.top) / (innerHeight * 0.75)));
      const value = Math.round(progress * 17) / 2;
      if (value !== last) {
        last = value;
        rate.value = value;
        show(value);
      }
    };
    const stop = () => { touched = true; };
    rate.addEventListener("pointerdown", stop);
    rate.addEventListener("keydown", stop);
    addEventListener("scroll", () => { if (!frame) frame = requestAnimationFrame(follow); }, { passive: true });
    follow();
  }
  const streak = document.getElementById("streak");
  document.getElementById("streak-btn")?.addEventListener("click", () => {
    streak.textContent = Number(streak.textContent) + 1;
  });
  const episodes = [...document.querySelectorAll(".eps button")];
  const seen = document.getElementById("seen");
  episodes.forEach((button) => button.addEventListener("click", () => {
    button.setAttribute("aria-pressed", String(button.getAttribute("aria-pressed") !== "true"));
    const count = episodes.filter((b) => b.getAttribute("aria-pressed") === "true").length;
    seen.textContent = seen.dataset.format.replace("{n}", count);
    document.getElementById("seen-bar").style.width = (count / episodes.length) * 100 + "%";
  }));
  const pick = document.getElementById("pick");
  if (pick) {
    const picks = JSON.parse(pick.dataset.picks);
    let index = 0;
    document.getElementById("pick-btn").addEventListener("click", () => {
      index = (index + 1) % picks.length;
      pick.textContent = picks[index];
    });
  }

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
