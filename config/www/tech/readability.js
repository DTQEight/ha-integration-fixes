(() => {
  const FIX = "data-rd-fix";
  const lum = (c) => {
    const m = (c || "").match(/[\d.]+/g);
    if (!m || m.length < 3) return null;
    const [r, g, b, a] = m.map(Number);
    if (a !== undefined && a < 0.08) return null;
    return (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255;
  };
  const effBg = (el) => {
    let n = el, guard = 0;
    while (n && guard++ < 12) {
      const L = lum(getComputedStyle(n).backgroundColor);
      if (L !== null) return { node: n, L };
      n = n.parentElement || (n.getRootNode && n.getRootNode().host);
    }
    return null;
  };
  const paintField = (el) => {
    el.style.setProperty("color", "#e8f2ff", "important");
    el.style.setProperty("caret-color", "#22d3ee", "important");
    const bg = effBg(el);
    if (bg && bg.node !== el) {
      bg.node.style.setProperty("background-color", "#0f1b2d", "important");
      bg.node.style.setProperty("border-color", "rgba(148,163,184,.35)", "important");
    } else {
      el.style.setProperty("background-color", "#0f1b2d", "important");
    }
    const root = el.getRootNode();
    if (root && root.querySelectorAll) {
      root.querySelectorAll("label,.mdc-floating-label,.label,.caption").forEach((s) => {
        s.style.setProperty("color", "#93b0cc", "important");
      });
    }
    el.setAttribute(FIX, "1");
  };
  const walk = (root) => {
    root.querySelectorAll("input,textarea,select").forEach((el) => {
      if (el.hasAttribute(FIX)) return;
      const bg = effBg(el);
      if (!bg || bg.L <= 0.72) return;
      paintField(el);
    });
    root.querySelectorAll("*").forEach((el) => { if (el.shadowRoot) walk(el.shadowRoot); });
  };
  const run = () => { try { walk(document); } catch (e) {} };
  setInterval(run, 600);
  window.addEventListener("location-changed", run);
  setTimeout(run, 500);
})();