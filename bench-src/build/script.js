// Scene grid: play a clip only while it is on screen.
const grid = [...document.querySelectorAll(".dgrid video")];
if ("IntersectionObserver" in window) {
  const io = new IntersectionObserver(es => es.forEach(e => {
    if (e.isIntersecting) e.target.play().catch(() => {}); else e.target.pause();
  }), { threshold: 0.25 });
  grid.forEach(v => io.observe(v));
} else grid.forEach(v => v.play().catch(() => {}));

// Synced players: the first video leads; the others follow it. Small drift is corrected by nudging speed.
function syncGroup(vids) {
  const lead = vids[0], rest = vids.slice(1);
  const snap = () => rest.forEach(v => { if (!v.seeking && Math.abs(v.currentTime - lead.currentTime) > 0.04) v.currentTime = lead.currentTime; });
  const follow = () => {
    const base = lead.playbackRate;
    rest.forEach(v => {
      if (v.seeking || v.readyState < 2) return;
      const d = v.currentTime - lead.currentTime;
      if (Math.abs(d) > 1) { v.currentTime = lead.currentTime; v.playbackRate = base; }
      else if (Math.abs(d) > 0.06) v.playbackRate = base * Math.min(1.25, Math.max(0.75, 1 - d));
      else if (v.playbackRate !== base) v.playbackRate = base;
    });
  };
  const startRest = () => rest.forEach(v => { v.playbackRate = lead.playbackRate; v.play().catch(() => {}); });
  lead.addEventListener("play", () => { snap(); startRest(); });
  lead.addEventListener("playing", startRest);
  lead.addEventListener("waiting", () => rest.forEach(v => v.pause()));
  lead.addEventListener("pause", () => { rest.forEach(v => v.pause()); snap(); });
  lead.addEventListener("seeked", snap);
  lead.addEventListener("ratechange", () => rest.forEach(v => { v.playbackRate = lead.playbackRate; }));
  lead.addEventListener("timeupdate", () => { if (!lead.paused) follow(); });
  lead.addEventListener("ended", () => rest.forEach(v => v.pause()));
  return lead;
}

// A synced group that loops: returns its lead video.
function loopGroup(box) {
  const vids = [...box.querySelectorAll("video")];
  vids.forEach(v => { v.loop = false; });
  const lead = syncGroup(vids);
  lead.addEventListener("ended", () => { lead.currentTime = 0; lead.play().catch(() => {}); });
  return lead;
}
function whileOnScreen(box, play, pause) {
  if ("IntersectionObserver" in window) {
    new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) play(); else pause(); }), { threshold: 0.2 }).observe(box);
  } else play();
}

// Pipeline: loop in sync while on screen.
const pipe = document.querySelector(".pipe");
if (pipe) { const lead = loopGroup(pipe); whileOnScreen(pipe, () => lead.play().catch(() => {}), () => lead.pause()); }

// Opening strip: one scene at a time; the tabs switch all four videos together.
const heroBox = document.getElementById("hero");
if (heroBox) {
  const sets = [...heroBox.querySelectorAll(".herov")];
  const leads = new Map(sets.map(s => [s, loopGroup(s)]));
  let cur = sets.find(s => !s.hidden) || sets[0], seen = false;
  const playCur = () => { seen = true; leads.get(cur).play().catch(() => {}); };
  whileOnScreen(heroBox, playCur, () => { seen = false; leads.get(cur).pause(); });
  heroBox.querySelectorAll(".hsw button").forEach(b => b.addEventListener("click", () => {
    const next = sets.find(s => s.dataset.k === b.dataset.k);
    if (!next || next === cur) return;
    leads.get(cur).pause();
    cur.hidden = true; next.hidden = false; cur = next;
    heroBox.querySelectorAll(".hsw button").forEach(x => x.setAttribute("aria-pressed", String(x === b)));
    const vids = [...next.querySelectorAll("video")];
    vids.forEach(v => { if (v.preload === "none") { v.preload = "auto"; v.load(); } v.currentTime = 0; });
    if (seen) playCur();
  }));
}

// Reconstructions: play with buttons; load only when opened.
document.querySelectorAll("details.rp").forEach(sec => {
  const vids = [...sec.querySelectorAll(".row video")];
  const lead = syncGroup(vids);
  const play = sec.querySelector(".play"), rate = sec.querySelector(".rate");
  const load = () => vids.forEach(v => { if (v.preload === "none") { v.preload = "auto"; v.load(); } });
  sec.addEventListener("toggle", () => { if (sec.open) load(); else vids.forEach(v => v.pause()); });
  const label = () => { play.textContent = lead.paused ? "Play all" : "Pause all"; };
  play.addEventListener("click", () => { load(); if (lead.paused) lead.play().catch(() => {}); else lead.pause(); });
  sec.querySelector(".restart").addEventListener("click", () => vids.forEach(v => { v.currentTime = 0; }));
  rate.addEventListener("change", () => { lead.playbackRate = +rate.value; });
  ["play", "pause", "ended"].forEach(ev => lead.addEventListener(ev, label));
  lead.addEventListener("ratechange", () => { rate.value = String(lead.playbackRate); });
});

// "play at m:ss" in a worked example: open that scene's videos and start just before the moment.
document.querySelectorAll("a.seek").forEach(a => a.addEventListener("click", e => {
  e.preventDefault();
  const sec = document.getElementById(a.dataset.scene);
  for (let p = sec; p; p = p.parentElement) if (p.tagName === "DETAILS") p.open = true;
  const lead = sec.querySelector(".row video");
  sec.scrollIntoView({ behavior: "smooth", block: "start" });
  const go = () => { lead.currentTime = Math.max(0, +a.dataset.t - 1.5); lead.play().catch(() => {}); };
  if (lead.readyState >= 1) go(); else lead.addEventListener("loadedmetadata", go, { once: true });
}));

// Click a photo to see it large.
const lb = document.getElementById("lb"), lbImg = lb.querySelector("img");
document.querySelectorAll(".egrid img, .pipe img, .kgrid img, .wgrid img, .tools img, .m8 img").forEach(i => i.addEventListener("click", () => { lbImg.src = i.src; lbImg.alt = i.alt; lb.hidden = false; }));
lb.addEventListener("click", () => { lb.hidden = true; });
document.addEventListener("keydown", e => { if (e.key === "Escape") lb.hidden = true; });
// light/dark toggle, remembered per browser (same behaviour as the personal site)
(() => {
  const root = document.documentElement;
  try { const s = localStorage.getItem("theme"); if (s === "light" || s === "dark") root.setAttribute("data-theme", s); } catch (e) {}
  const b = document.querySelector("button.theme");
  if (!b) return;
  b.addEventListener("click", () => {
    const cur = root.getAttribute("data-theme") || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
    const next = cur === "dark" ? "light" : "dark";
    root.setAttribute("data-theme", next);
    try { localStorage.setItem("theme", next); } catch (e) {}
  });
})();
