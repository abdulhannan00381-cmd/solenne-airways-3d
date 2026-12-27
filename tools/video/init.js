// virtual clock: once __manual is on, time only moves when the recorder says so
(() => { const real = performance.now.bind(performance), raf = window.requestAnimationFrame.bind(window); let q = [], id = 1, t = 0, on = false; window.__rafReal = raf;
  performance.now = () => on ? t : real();
  window.requestAnimationFrame = f => { if (!on) return raf(x => { if (on) q.push([id++, f]); else f(x); }); q.push([++id, f]); return id; };
  window.__manual = () => { t = real(); on = true; };
  window.__step = ms => { t += ms; const a = q; q = []; for (const [, f] of a) f(t); for (const an of document.getAnimations()) { if (hold(an)) continue; const end = an.effect.getComputedTiming().endTime, n = Number(an.currentTime || 0) + ms; if (n >= end) an.finish(); else an.currentTime = n; } };
  // a panel that has just appeared starts at its first moment, however long the picture takes to save
  const seen = new WeakSet(), hold = an => { if (seen.has(an)) return false; seen.add(an); an.pause(); an.currentTime = 0; return true; }; window.__hold = () => document.getAnimations().forEach(hold); })();
