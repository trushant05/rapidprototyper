/**
 * Interactive Mermaid Pan, Zoom, 1:1 Readability & Node-Focus Controller.
 *
 * Zero external dependencies (no D3 CDN). Enhances every rendered
 * `.mermaid-container` and `.mermaid-container-fullscreen` modal with:
 *   - Floating Obsidian toolbar (- / 100% / + / 1:1) aligned with fullscreen btn
 *   - Smooth mouse & touch drag-to-pan
 *   - Ctrl/Cmd + wheel (and trackpad pinch) cursor-centered zoom inline
 *   - Bare wheel zoom inside fullscreen modal (never hijacks page scroll)
 *   - Double-click toggle between fit (100%) and crisp 1:1 readable zoom
 *   - Click-a-node focus highlight with dimming of unrelated nodes
 */
(function () {
  "use strict";

  const MIN_SCALE = 0.6;
  const MAX_SCALE = 5.0;
  const ZOOM_STEP = 0.25;

  function clamp(val, min, max) {
    return Math.min(max, Math.max(min, val));
  }

  function getReadableScale(pre, svg) {
    if (!pre || !svg) return 1.65;
    const vb = svg.viewBox && svg.viewBox.baseVal;
    const renderedRect = svg.getBoundingClientRect();
    if (vb && vb.width > 0 && renderedRect.width > 0) {
      const currentTransform = svg.style.transform;
      const scaleMatch = currentTransform && currentTransform.match(/scale\(([\d.]+)\)/);
      const curScale = scaleMatch ? parseFloat(scaleMatch[1]) || 1 : 1;
      const baseWidth = renderedRect.width / curScale;
      const nativeRatio = vb.width / baseWidth;
      if (nativeRatio > 1.2) {
        return clamp(nativeRatio, 1.45, 4.0);
      }
    }
    return 1.65;
  }

  function clearNodeFocus(svg) {
    if (!svg) return;
    svg.querySelectorAll("g.node").forEach((n) => {
      n.classList.remove("rg-node-focus", "rg-node-dim");
    });
  }

  function enhanceMermaidContainer(container, isModal) {
    if (!container) return;
    const pre = container.querySelector("pre.mermaid");
    if (!pre) return;
    const svg = pre.querySelector("svg");
    if (!svg) return;

    // If theme switched and sphinxcontrib-mermaid replaced the SVG inside an already-bound container
    if (container.dataset.mermaidInteractive === "true") {
      if (container._mermaidLastSvg && container._mermaidLastSvg !== svg) {
        container._mermaidLastSvg = svg;
        if (typeof container._mermaidReset === "function") {
          container._mermaidReset();
        }
      }
      return;
    }

    container.dataset.mermaidInteractive = "true";
    container._mermaidLastSvg = svg;
    container.classList.add("mermaid-interactive");
    pre.classList.add("mermaid-viewport");

    // Reset any cloned transform or focus highlight (e.g., when cloned into fullscreen modal)
    svg.style.transform = "";
    clearNodeFocus(svg);

    const state = {
      scale: 1,
      tx: 0,
      ty: 0,
      dragging: false,
      captured: false,
      pointerId: null,
      startX: 0,
      startY: 0,
      originTx: 0,
      originTy: 0,
      moved: false,
      downNode: null,
    };

    const toolbar = document.createElement("div");
    toolbar.className = "mermaid-zoom-toolbar";
    toolbar.setAttribute("role", "toolbar");
    toolbar.setAttribute("aria-label", "Diagram zoom controls");
    toolbar.innerHTML =
      '<button type="button" class="mzt-btn" data-action="out" title="Zoom out (-)" aria-label="Zoom out">&minus;</button>' +
      '<button type="button" class="mzt-pct" data-action="reset" title="Reset view (100%)" aria-label="Reset zoom">100%</button>' +
      '<button type="button" class="mzt-btn" data-action="in" title="Zoom in (+)" aria-label="Zoom in">+</button>' +
      '<button type="button" class="mzt-fit" data-action="readable" title="Toggle native readable text size" aria-label="Toggle 1 to 1 readable scale">1:1</button>';
    container.appendChild(toolbar);

    const hint = document.createElement("div");
    hint.className = "mermaid-zoom-hint";
    hint.textContent = isModal
      ? "Drag to pan \u00b7 Scroll to zoom \u00b7 Double-click to toggle 1:1 \u00b7 Esc to close"
      : "Drag to pan \u00b7 Ctrl/\u2318+scroll or +/\u2212 to zoom \u00b7 Click node to focus";
    container.appendChild(hint);

    const pctBtn = toolbar.querySelector(".mzt-pct");
    const fitBtn = toolbar.querySelector(".mzt-fit");

    function applyTransform() {
      const currentSvg = pre.querySelector("svg");
      if (!currentSvg) return;
      container._mermaidLastSvg = currentSvg;
      currentSvg.style.transformOrigin = "center center";
      currentSvg.style.transform =
        "translate(" +
        state.tx.toFixed(1) +
        "px, " +
        state.ty.toFixed(1) +
        "px) scale(" +
        state.scale.toFixed(3) +
        ")";
      if (pctBtn) {
        pctBtn.textContent = Math.round(state.scale * 100) + "%";
      }
      const isModified =
        Math.abs(state.scale - 1) > 0.02 || Math.abs(state.tx) > 2 || Math.abs(state.ty) > 2;
      container.classList.toggle("is-zoomed", isModified);
      if (fitBtn) {
        fitBtn.classList.toggle("is-active", state.scale > 1.2);
      }
    }

    function setScale(nextScale, pivotX, pivotY) {
      const clamped = clamp(nextScale, MIN_SCALE, MAX_SCALE);
      if (typeof pivotX === "number" && typeof pivotY === "number") {
        const rect = pre.getBoundingClientRect();
        const cx = rect.left + rect.width / 2;
        const cy = rect.top + rect.height / 2;
        const dx = pivotX - cx - state.tx;
        const dy = pivotY - cy - state.ty;
        const ratio = clamped / state.scale;
        state.tx += dx * (1 - ratio);
        state.ty += dy * (1 - ratio);
      }
      state.scale = clamped;
      applyTransform();
    }

    function resetView() {
      state.scale = 1;
      state.tx = 0;
      state.ty = 0;
      applyTransform();
    }

    function toggleReadable(pivotX, pivotY) {
      const currentSvg = pre.querySelector("svg");
      if (Math.abs(state.scale - 1) < 0.12) {
        setScale(getReadableScale(pre, currentSvg), pivotX, pivotY);
      } else {
        resetView();
      }
    }

    container._mermaidReset = resetView;

    toolbar.addEventListener("click", (e) => {
      const btn = e.target.closest("button[data-action]");
      if (!btn) return;
      e.preventDefault();
      e.stopPropagation();
      const action = btn.dataset.action;
      if (action === "in") setScale(state.scale + ZOOM_STEP);
      else if (action === "out") setScale(state.scale - ZOOM_STEP);
      else if (action === "reset") resetView();
      else if (action === "readable") toggleReadable();
    });

    // Mouse & touch drag-to-pan (defer pointer capture until real drag movement so clicks hit g.node)
    pre.addEventListener("pointerdown", (e) => {
      if (e.button !== 0 && e.pointerType === "mouse") return;
      if (e.target.closest(".mermaid-zoom-toolbar") || e.target.closest(".mermaid-fullscreen-btn")) {
        return;
      }
      state.dragging = true;
      state.captured = false;
      state.pointerId = e.pointerId;
      state.moved = false;
      state.startX = e.clientX;
      state.startY = e.clientY;
      state.originTx = state.tx;
      state.originTy = state.ty;
      state.downNode = e.target.closest("g.node");
    });

    pre.addEventListener("pointermove", (e) => {
      if (!state.dragging) return;
      const dx = e.clientX - state.startX;
      const dy = e.clientY - state.startY;
      if (!state.moved && (Math.abs(dx) > 4 || Math.abs(dy) > 4)) {
        state.moved = true;
        pre.classList.add("is-dragging");
        if (!state.captured) {
          state.captured = true;
          try {
            pre.setPointerCapture(e.pointerId);
          } catch (_) {}
        }
      }
      if (!state.moved) return;
      state.tx = state.originTx + dx;
      state.ty = state.originTy + dy;
      applyTransform();
    });

    const endDrag = (e) => {
      if (!state.dragging) return;
      state.dragging = false;
      pre.classList.remove("is-dragging");
      if (state.captured) {
        state.captured = false;
        try {
          pre.releasePointerCapture(e.pointerId);
        } catch (_) {}
      }
    };
    pre.addEventListener("pointerup", endDrag);
    pre.addEventListener("pointercancel", endDrag);

    // Wheel zoom: always active in fullscreen modal; Ctrl/Cmd + wheel inline so page scroll stays smooth
    pre.addEventListener(
      "wheel",
      (e) => {
        if (!isModal && !e.ctrlKey && !e.metaKey) {
          return;
        }
        e.preventDefault();
        const factor = e.deltaY < 0 ? 1.12 : 0.89;
        setScale(state.scale * factor, e.clientX, e.clientY);
      },
      { passive: false }
    );

    // Double-click toggles 1:1 readable zoom and 100% fit
    pre.addEventListener("dblclick", (e) => {
      if (e.target.closest(".mermaid-zoom-toolbar") || e.target.closest(".mermaid-fullscreen-btn")) {
        return;
      }
      e.preventDefault();
      toggleReadable(e.clientX, e.clientY);
    });

    // Click node to focus-highlight; click empty diagram background to clear
    pre.addEventListener("click", (e) => {
      if (state.moved) {
        state.moved = false;
        state.downNode = null;
        return;
      }
      const currentSvg = pre.querySelector("svg");
      if (!currentSvg) return;
      const node = e.target.closest("g.node") || state.downNode;
      state.downNode = null;
      const allNodes = currentSvg.querySelectorAll("g.node");
      if (node && currentSvg.contains(node)) {
        const alreadyActive = node.classList.contains("rg-node-focus");
        allNodes.forEach((n) => n.classList.remove("rg-node-focus", "rg-node-dim"));
        if (!alreadyActive) {
          allNodes.forEach((n) => {
            if (n === node) n.classList.add("rg-node-focus");
            else n.classList.add("rg-node-dim");
          });
        }
      } else {
        clearNodeFocus(currentSvg);
      }
    });

    applyTransform();
  }

  function scanAndEnhance() {
    document.querySelectorAll(".mermaid-container").forEach((c) => {
      enhanceMermaidContainer(c, false);
    });
    document.querySelectorAll(".mermaid-container-fullscreen").forEach((c) => {
      // Fullscreen modal replaces innerHTML on each open, so re-bind cleanly when toolbar is absent
      if (!c.querySelector(".mermaid-zoom-toolbar") && c.querySelector("pre.mermaid svg")) {
        c.dataset.mermaidInteractive = "";
        enhanceMermaidContainer(c, true);
      }
    });
  }

  function init() {
    scanAndEnhance();
    const observer = new MutationObserver(() => {
      scanAndEnhance();
    });
    observer.observe(document.body, { childList: true, subtree: true });
    window.addEventListener("load", () => {
      setTimeout(scanAndEnhance, 250);
      setTimeout(scanAndEnhance, 900);
    });
  }

  if (document.readyState !== "loading") {
    init();
  } else {
    document.addEventListener("DOMContentLoaded", init);
  }
})();
