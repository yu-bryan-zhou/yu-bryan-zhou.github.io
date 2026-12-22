const ICON = {
  pause: '<svg viewBox="0 0 16 16" aria-hidden="true"><rect x="4" y="3" width="3" height="10" rx="1"/><rect x="9" y="3" width="3" height="10" rx="1"/></svg>',
  play: '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M5 3.3v9.4c0 .5.5.8.9.5l7.3-4.7c.4-.2.4-.8 0-1L5.9 2.8c-.4-.3-.9 0-.9.5z"/></svg>'};
// Scene grid: play a clip only while it is on screen.
const grid = [...document.querySelectorAll(".dgrid video, .mvids video")];
grid.forEach(v => scrubbers([v], v));
const gridState = new Map(grid.map(v => [v, pauseControl([v], v, true)]));
if ("IntersectionObserver" in window) {
  const io = new IntersectionObserver(es => es.forEach(e => {
    if (e.isIntersecting) { if (!gridState.get(e.target).user) e.target.play().catch(() => {}); } else e.target.pause();
  }), { threshold: 0.25 });
  grid.forEach(v => io.observe(v));
} else grid.forEach(v => v.play().catch(() => {}));

// Twelve-task explorer: the list follows the clip; choosing a task jumps to it.
document.querySelectorAll(".mtasks").forEach(fig => {
  const v = fig.querySelector("video"), bs = [...fig.querySelectorAll("li button")], name = fig.querySelector(".mnow b"), note = fig.querySelector(".mnow span");
  const t0 = bs.map(b => +b.dataset.t), step = t0[1] - t0[0], intro = [name.textContent, note.textContent];
  let cur = -2, raf = 0;
  const paint = () => {
    const t = v.currentTime + 0.27, i = t < t0[0] ? -1 : Math.min(bs.length - 1, Math.floor((t - t0[0]) / step));   // 0.27 s: halfway through the sweep
    if (i !== cur) {
      cur = i;
      bs.forEach((b, k) => { if (k === i) b.setAttribute("aria-current", "true"); else { b.removeAttribute("aria-current"); b.style.removeProperty("--p"); } });
      name.textContent = i < 0 ? intro[0] : bs[i].textContent;
      note.textContent = i < 0 ? intro[1] : bs[i].dataset.b.startsWith("rarely") ? bs[i].dataset.b : "usual benchmark: " + bs[i].dataset.b;
    }
    if (i >= 0) bs[i].style.setProperty("--p", Math.min(1, (t - t0[i]) / step));
    raf = v.paused ? 0 : requestAnimationFrame(paint);
  };
  const kick = () => { if (!raf) raf = requestAnimationFrame(paint); };
  ["play", "seeked", "loadedmetadata"].forEach(e => v.addEventListener(e, kick));
  bs.forEach((b, i) => b.addEventListener("click", () => { v.currentTime = t0[i] + 0.6; }));
});

// Pause / resume: a small round button on the first video of each group; clicking any video of the group does the same.
// A pause made by the viewer sticks: scrolling away and back does not restart those videos.
function pauseControl(vids, lead, single) {
  const st = { user: false };
  const w = document.createElement("div"); w.className = single ? "vw one" : "vw";
  vids[0].before(w); w.append(vids[0]);
  const b = document.createElement("button"); b.type = "button"; b.className = "vt"; w.append(b);
  let raf = 0;
  const paint = () => { raf = 0; const p = lead.paused;
    b.innerHTML = p ? ICON.play : ICON.pause; b.classList.toggle("off", p);
    b.setAttribute("aria-label", p ? (single ? "Play video" : "Play these videos") : (single ? "Pause video" : "Pause these videos")); };
  ["play", "pause"].forEach(e => lead.addEventListener(e, () => { if (!raf) raf = requestAnimationFrame(paint); }));
  paint();
  const toggle = () => { if (lead.paused) { st.user = false; lead.play().catch(() => {}); } else { st.user = true; lead.pause(); } };
  b.addEventListener("click", e => { e.stopPropagation(); toggle(); });
  vids.forEach(v => { v.classList.add("tap"); v.addEventListener("click", toggle); });
  return st;
}

// Progress bars: one under each video. Dragging (or clicking) any bar moves every video of its group to the same moment.
function scrubbers(vids, lead) {
  const bars = vids.map(v => {
    const s = document.createElement("div");
    s.className = "scrub"; s.tabIndex = 0;
    s.setAttribute("role", "slider");
    s.setAttribute("aria-label", vids.length > 1 ? "Position of all videos in this group" : "Video position");
    s.setAttribute("aria-valuemin", "0"); s.setAttribute("aria-valuemax", "100"); s.setAttribute("aria-valuenow", "0");
    s.append(document.createElement("i"), document.createElement("b"));
    v.insertAdjacentElement("afterend", s);
    return s;
  });
  const frac = () => (isFinite(lead.duration) && lead.duration > 0 ? Math.min(1, lead.currentTime / lead.duration) : 0);
  let drag = null, raf = 0, want = null, resume = false;
  const paint = f => bars.forEach(s => { s.style.setProperty("--p", f); s.setAttribute("aria-valuenow", String(Math.round(f * 100))); });
  const loop = () => { paint(drag ?? frac()); raf = (!lead.paused || drag !== null) ? requestAnimationFrame(loop) : 0; };
  const kick = () => { if (!raf) raf = requestAnimationFrame(loop); };
  ["play", "pause", "seeked", "timeupdate", "loadedmetadata"].forEach(e => lead.addEventListener(e, kick));
  // Seek all videos to the latest wanted position; while one seek is running, only the newest request is kept.
  const apply = () => {
    if (want === null) return;
    if (!isFinite(lead.duration)) { lead.addEventListener("loadedmetadata", apply, { once: true }); return; }
    if (lead.seeking) { lead.addEventListener("seeked", apply, { once: true }); return; }
    const t = Math.min(lead.duration - 0.05, Math.max(0, want * lead.duration)); want = null;
    vids.forEach(v => { v.currentTime = t; });
  };
  const seekTo = f => {
    want = f;
    vids.forEach(v => { if (v.preload === "none") { v.preload = "auto"; v.load(); } });
    requestAnimationFrame(apply);
  };
  bars.forEach(s => {
    const at = e => { const r = s.getBoundingClientRect(); return Math.min(1, Math.max(0, (e.clientX - r.left) / r.width)); };
    s.addEventListener("pointerdown", e => {
      if (e.button !== 0) return;
      e.preventDefault(); s.setPointerCapture(e.pointerId); s.classList.add("on");
      resume = !lead.paused; lead.pause();
      drag = at(e); kick(); seekTo(drag);
    });
    s.addEventListener("pointermove", e => { if (drag === null) return; drag = at(e); seekTo(drag); });
    const end = () => {
      if (drag === null) return;
      drag = null; s.classList.remove("on"); kick();
      if (resume) lead.play().catch(() => {});
    };
    s.addEventListener("pointerup", end); s.addEventListener("pointercancel", end);
    s.addEventListener("keydown", e => {
      const step = { ArrowRight: 2, ArrowLeft: -2 }[e.key];
      if (!step || !isFinite(lead.duration)) return;
      e.preventDefault(); seekTo(Math.min(1, Math.max(0, (lead.currentTime + step) / lead.duration))); kick();
    });
  });
}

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
  scrubbers(vids, lead);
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
if (pipe) {
  const lead = loopGroup(pipe), st = pauseControl([...pipe.querySelectorAll("video")], lead);
  whileOnScreen(pipe, () => { if (!st.user) lead.play().catch(() => {}); }, () => lead.pause());
}

// Opening strip: one scene at a time; the tabs switch all four videos together.
const heroBox = document.getElementById("hero");
if (heroBox) {
  const sets = [...heroBox.querySelectorAll(".herov")];
  const leads = new Map(sets.map(s => [s, loopGroup(s)]));
  const states = new Map(sets.map(s => [s, pauseControl([...s.querySelectorAll("video")], leads.get(s))]));
  let cur = sets.find(s => !s.hidden) || sets[0], seen = false;
  const playCur = () => { seen = true; if (!states.get(cur).user) leads.get(cur).play().catch(() => {}); };
  whileOnScreen(heroBox, playCur, () => { seen = false; leads.get(cur).pause(); });
  heroBox.querySelectorAll(".hsw button").forEach(b => b.addEventListener("click", () => {
    const next = sets.find(s => s.dataset.k === b.dataset.k);
    if (!next || next === cur) return;
    leads.get(cur).pause();
    cur.hidden = true; next.hidden = false; cur = next; states.get(cur).user = false;
    heroBox.querySelectorAll(".hsw button").forEach(x => x.setAttribute("aria-pressed", String(x === b)));
    const strip = b.parentElement;   // on phones the tabs scroll sideways: bring the chosen one into view
    if (strip.scrollWidth > strip.clientWidth) strip.scrollTo({left: b.offsetLeft - strip.offsetLeft - (strip.clientWidth - b.offsetWidth) / 2, behavior: "smooth"});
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
document.querySelectorAll(".egrid img, .pipe img, .kgrid img, .xgrid img, .wgrid img, .tools img, .m8 img, .pg2 img").forEach(i => i.addEventListener("click", () => { lbImg.src = i.src; lbImg.alt = i.alt; lb.hidden = false; }));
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
