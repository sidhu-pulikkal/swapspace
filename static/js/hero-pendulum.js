/* PendulumWipeHero: SWAPSPACE edition (plain JavaScript port). */

document.addEventListener("DOMContentLoaded", function () {
  var root = document.getElementById("pwh-root");
  if (!root) {
    return;
  }

  var faceR = document.getElementById("pwh-face-r");
  var headL = document.getElementById("pwh-head-l");
  var headR = document.getElementById("pwh-head-r");
  var shadeEl = document.getElementById("pwh-shade");
  var ropeEl = document.getElementById("pwh-rope-main");
  var ropeShEl = document.getElementById("pwh-rope-shadow");
  var ropeHiEl = document.getElementById("pwh-rope-highlight");
  var boxEl = document.getElementById("pwh-charm-box");
  var charmBtn = document.getElementById("pwh-charm-btn");
  var liveEl = document.getElementById("pwh-live");

  if (!faceR || !headL || !headR || !shadeEl || !ropeEl || !ropeShEl || !ropeHiEl || !boxEl || !charmBtn) {
    return;
  }

  var INK = "#0A0A0A";
  var BONE = "#F5F5F5";
  var GRAY = "#9A9A9A";
  var OUTLINE = "fill='" + INK + "' stroke='" + BONE + "' stroke-width='6' stroke-linejoin='round'";

  function charmSvg(body) {
    return (
      "data:image/svg+xml;utf8," +
      encodeURIComponent(
        "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 240 292'>" +
          "<circle cx='120' cy='20' r='14' fill='none' stroke='#A8A8A8' stroke-width='6'/>" +
          "<rect x='112' y='32' width='16' height='40' rx='4' fill='#A8A8A8'/>" +
          body +
          "</svg>"
      )
    );
  }

  var calcKeys = "";
  [84, 120, 156].forEach(function (x) {
    [150, 185, 220, 255].forEach(function (y) {
      var fill = x === 156 ? GRAY : BONE;
      calcKeys += "<circle cx='" + x + "' cy='" + y + "' r='11' fill='" + fill + "'/>";
    });
  });

  var CHARMS = [
    charmSvg("<rect x='50' y='50' width='140' height='232' rx='22' " + OUTLINE + "/><rect x='68' y='70' width='104' height='50' rx='8' fill='" + BONE + "'/>" + calcKeys),
    charmSvg(
      "<rect x='85' y='68' width='70' height='34' rx='8' " + OUTLINE + "/><rect x='28' y='92' width='184' height='156' rx='22' " + OUTLINE + "/>" +
        "<circle cx='120' cy='170' r='50' " + OUTLINE + "/><circle cx='120' cy='170' r='28' fill='" + BONE + "'/><circle cx='110' cy='160' r='8' fill='" + GRAY + "'/>" +
        "<rect x='42' y='106' width='30' height='16' rx='4' fill='" + BONE + "'/><circle cx='184' cy='116' r='7' fill='" + GRAY + "'/>"
    ),
    charmSvg(
      "<rect x='106' y='54' width='28' height='36' rx='6' " + OUTLINE + "/><rect x='113' y='86' width='14' height='104' fill='" + BONE + "'/>" +
        "<circle cx='120' cy='205' r='34' fill='" + BONE + "' stroke='" + BONE + "' stroke-width='12'/><circle cx='120' cy='246' r='38' fill='" + BONE + "' stroke='" + BONE + "' stroke-width='12'/>" +
        "<circle cx='120' cy='205' r='34' fill='" + INK + "'/><circle cx='120' cy='246' r='38' fill='" + INK + "'/><rect x='84' y='205' width='72' height='41' fill='" + INK + "'/>" +
        "<circle cx='120' cy='226' r='11' fill='" + BONE + "'/><rect x='102' y='252' width='36' height='6' rx='3' fill='" + BONE + "'/>"
    ),
    charmSvg(
      "<rect x='114' y='170' width='12' height='88' rx='3' fill='" + BONE + "'/><rect x='96' y='128' width='48' height='48' rx='8' " + OUTLINE + "/>" +
        "<rect x='138' y='128' width='36' height='96' rx='12' " + OUTLINE + "/><rect x='128' y='216' width='56' height='48' rx='10' " + OUTLINE + "/>" +
        "<rect x='60' y='62' width='120' height='72' rx='18' " + OUTLINE + "/><rect x='76' y='86' width='60' height='6' rx='3' fill='" + BONE + "'/><rect x='76' y='102' width='60' height='6' rx='3' fill='" + BONE + "'/>" +
        "<rect x='140' y='228' width='32' height='8' rx='3' fill='" + GRAY + "'/>"
    ),
    charmSvg(
      "<polygon points='96,214 144,214 120,272' " + OUTLINE + "/><rect x='96' y='62' width='48' height='156' rx='12' " + OUTLINE + "/>" +
        "<rect x='132' y='76' width='6' height='80' rx='3' fill='" + BONE + "'/><rect x='96' y='176' width='48' height='10' fill='" + BONE + "'/><circle cx='120' cy='267' r='4' fill='" + BONE + "'/>"
    ),
    charmSvg(
      "<polygon points='80,66 160,66 146,122 94,122' " + OUTLINE + "/><ellipse cx='120' cy='66' rx='40' ry='10' fill='" + BONE + "'/>" +
        "<rect x='94' y='118' width='52' height='160' rx='12' " + OUTLINE + "/><rect x='112' y='150' width='16' height='30' rx='8' fill='" + BONE + "'/>" +
        "<rect x='102' y='214' width='36' height='4' fill='" + BONE + "'/><rect x='102' y='230' width='36' height='4' fill='" + BONE + "'/><rect x='102' y='246' width='36' height='4' fill='" + BONE + "'/>"
    )
  ];

  var DEFAULT_QUESTIONS = [
    "NEED TOOLS\nFOR A DAY?",
    "FORGOT YOUR\nCALCULATOR?",
    "WHY BUY WHEN\nYOU CAN BORROW?"
  ];
  var DEFAULT_ANSWERS = [
    "BORROW FROM\nA NEIGHBOUR.",
    "SWAPSPACE\nHAS A SPARE.",
    "RETURN IT\nWHEN DONE."
  ];

  function parseCopyAttr(attrName, fallback) {
    try {
      var raw = root.getAttribute(attrName);
      if (!raw) {
        return fallback;
      }
      var parsed = JSON.parse(raw);
      return Array.isArray(parsed) && parsed.length ? parsed : fallback;
    } catch (_err) {
      return fallback;
    }
  }

  var questions = parseCopyAttr("data-questions", DEFAULT_QUESTIONS);
  var answers = parseCopyAttr("data-answers", DEFAULT_ANSWERS);

  var SWING = {
    g: 4.6,
    l1: 1,
    l2: 0.08,
    m1: 1.5,
    m2: 1,
    c1: 0.2,
    c2: 3,
    hand: 70,
    lagMax: 1.05,
    stop: 900,
    dt: 1 / 240
  };

  function swingAcc(s, torque) {
    var g = SWING.g;
    var l1 = SWING.l1;
    var l2 = SWING.l2;
    var m1 = SWING.m1;
    var m2 = SWING.m2;
    var c1 = SWING.c1;
    var c2 = SWING.c2;
    var d = s.a1 - s.a2;
    var den = 2 * m1 + m2 - m2 * Math.cos(2 * d);
    var acc1 =
      (-g * (2 * m1 + m2) * Math.sin(s.a1) -
        m2 * g * Math.sin(s.a1 - 2 * s.a2) -
        2 * Math.sin(d) * m2 * (s.w2 * s.w2 * l2 + s.w1 * s.w1 * l1 * Math.cos(d))) /
      (l1 * den);
    var acc2 =
      (2 *
        Math.sin(d) *
        (s.w1 * s.w1 * l1 * (m1 + m2) +
          g * (m1 + m2) * Math.cos(s.a1) +
          s.w2 * s.w2 * l2 * m2 * Math.cos(d))) /
      (l2 * den);
    return [acc1 - c1 * s.w1 + torque, acc2 - c2 * (s.w2 - s.w1)];
  }

  function charmAcc(s, acc1) {
    var g = SWING.g;
    var l1 = SWING.l1;
    var l2 = SWING.l2;
    var c2 = SWING.c2;
    var ax = l1 * (acc1 * Math.cos(s.a1) - s.w1 * s.w1 * Math.sin(s.a1));
    var ay = l1 * (acc1 * Math.sin(s.a1) + s.w1 * s.w1 * Math.cos(s.a1));
    return -((g + ay) * Math.sin(s.a2) + ax * Math.cos(s.a2)) / l2 - c2 * (s.w2 - s.w1);
  }

  function stepSwing(s, torque, dragTo, limAngle) {
    var dt = SWING.dt;
    var acc1;
    var acc2;
    if (dragTo === null) {
      var pair = swingAcc(s, torque);
      acc1 = pair[0];
      acc2 = pair[1];
    } else {
      acc1 = SWING.hand * (dragTo - s.a1) - 2 * Math.sqrt(SWING.hand) * s.w1;
      acc2 = charmAcc(s, acc1);
    }
    var lag = s.a2 - s.a1;
    var over = Math.abs(lag) - SWING.lagMax;
    if (over > 0) {
      acc2 -= Math.sign(lag) * (SWING.stop * over + 14 * Math.abs(s.w2 - s.w1));
    }
    s.w1 += acc1 * dt;
    s.w2 += acc2 * dt;
    var lim = Math.min(1.25, limAngle || 1.25);
    if (s.a1 > lim && s.w1 > 0) s.w1 = -Math.abs(s.w1) * 0.25;
    if (s.a1 < -lim && s.w1 < 0) s.w1 = Math.abs(s.w1) * 0.25;
    s.a1 = Math.max(-lim, Math.min(lim, s.a1 + s.w1 * dt));
    s.a2 += s.w2 * dt;
  }

  function amplitudeOf(s) {
    var w0sq = SWING.g / (SWING.l1 + SWING.l2);
    var e = (s.w1 * s.w1) / (2 * w0sq) + (1 - Math.cos(s.a1));
    return Math.acos(Math.max(-1, 1 - e));
  }

  function pumpTorque(s, target) {
    var err = target - amplitudeOf(s);
    var k = Math.max(-0.7, Math.min(0.9, 9 * err));
    return (k * s.w1) / (Math.abs(s.w1) + 0.25);
  }

  function angleFrom(p, x) {
    return Math.atan2(x[0] - p[0], x[1] - p[1]);
  }

  function rightOfLine(p, a, w, h) {
    var c = Math.cos(a);
    var s = Math.sin(a);
    function f(q) {
      return (q[0] - p[0]) * c - (q[1] - p[1]) * s;
    }
    var box = [
      [0, 0],
      [w, 0],
      [w, h],
      [0, h]
    ];
    var out = [];
    for (var i = 0; i < 4; i++) {
      var A = box[i];
      var B = box[(i + 1) % 4];
      var fa = f(A);
      var fb = f(B);
      if (fa >= 0) out.push(A);
      if ((fa >= 0) !== (fb >= 0)) {
        var t = fa / (fa - fb);
        out.push([A[0] + (B[0] - A[0]) * t, A[1] + (B[1] - A[1]) * t]);
      }
    }
    return out;
  }

  function spanOf(p, x0, y0, x1, y1) {
    var as = [
      angleFrom(p, [x0, y0]),
      angleFrom(p, [x1, y0]),
      angleFrom(p, [x1, y1]),
      angleFrom(p, [x0, y1])
    ];
    return [Math.min.apply(null, as), Math.max.apply(null, as)];
  }

  function hiddenSide(a, span) {
    if (a < span[0]) return "L";
    if (a > span[1]) return "R";
    return null;
  }

  function dropIn(t) {
    var u = Math.max(0, t - 0.15);
    if (u <= 0) return 0.55;
    var k = 1 - Math.exp(-5.2 * u) * Math.cos(7.5 * u);
    return 0.55 + 0.45 * Math.min(1.04, k);
  }

  function splitLines(str) {
    return str.split("\n");
  }

  var state = {
    s: { a1: -0.42, w1: 0, a2: -0.42, w2: 0 },
    faces: { L: 0, R: 0 },
    armed: { L: false, R: false },
    charmIdx: 0,
    w: 0,
    h: 0,
    fit: null,
    drag: null,
    lastUser: -1e9,
    t0: performance.now(),
    reduced: false,
    autoplay: true,
    hover: null
  };

  var mq = window.matchMedia("(prefers-reduced-motion: reduce)");
  state.reduced = mq.matches;
  if (state.reduced) {
    state.s.a1 = 0;
    state.s.a2 = 0;
  }
  mq.addEventListener("change", function () {
    state.reduced = mq.matches;
    if (state.reduced) {
      state.s.a1 = 0;
      state.s.a2 = 0;
      state.s.w1 = 0;
      state.s.w2 = 0;
    }
  });

  function geo(w, h, reduced) {
    var px = reduced ? Math.max(16, Math.min(48, w * 0.034)) * 0.5 : w / 2;
    var anchorRatio = w < 520 ? 0.58 : 0.65;
    var base = Math.max(w < 900 ? 1.1 * h : 0.72 * h, Math.min(1.9 * h, 1.25 * w));
    var py = Math.min(anchorRatio * h - base, -(w / 2) / Math.tan(0.72));
    var L = anchorRatio * h - py;
    var charmSize = Math.max(54, Math.min(104, h * 0.1, w * 0.16));
    var maxHalf = Math.max(48, w / 2 - charmSize / 2 - 16);
    var maxAngle = Math.asin(Math.min(0.92, maxHalf / L));
    return { L: L, p: [px, py], charm: charmSize, maxAngle: maxAngle };
  }

  function renderHeadline(el, text, fontSizePx, animateInitial) {
    el.innerHTML = "";
    if (fontSizePx) {
      el.style.fontSize = fontSizePx.toFixed(2) + "px";
    }
    var parts = splitLines(text);
    parts.forEach(function (lineText, idx) {
      var span = document.createElement("span");
      span.className = animateInitial ? "pwh-line pwh-in" : "pwh-line";
      if (animateInitial) {
        span.style.animationDelay = (0.55 + idx * 0.09).toFixed(2) + "s";
      }
      span.textContent = lineText;
      el.appendChild(span);
    });
  }

  function updateFacesDom(animateInitial) {
    var f = state.fit;
    var qIdx = state.faces.R % questions.length;
    var aIdx = state.faces.L % answers.length;
    renderHeadline(headR, questions[qIdx], f ? f.q[qIdx] : 0, animateInitial);
    renderHeadline(headL, answers[aIdx], f ? f.a[aIdx] : 0, animateInitial);
    if (liveEl) {
      liveEl.textContent =
        splitLines(questions[qIdx]).join(" ") + " " + splitLines(answers[aIdx]).join(" ");
    }
  }

  function renderCharmImage() {
    var cs = geo(state.w || 1440, state.h || 900, state.reduced).charm;
    boxEl.style.width = cs + "px";
    boxEl.style.height = (cs * 1.2167).toFixed(2) + "px";
    charmBtn.style.width = cs + "px";
    charmBtn.style.height = (cs * 1.2167).toFixed(2) + "px";

    var img = document.createElement("img");
    img.src = CHARMS[state.charmIdx % CHARMS.length];
    img.alt = "";
    img.width = Math.round(cs);
    img.height = Math.round(cs * 1.2167);
    img.draggable = false;
    charmBtn.innerHTML = "";
    charmBtn.appendChild(img);
  }

  function measure() {
    var rect = root.getBoundingClientRect();
    var w = rect.width;
    var h = rect.height;
    if (!w || !h) {
      return;
    }
    var g = Math.max(16, Math.min(48, w * 0.034));
    var canvas = document.createElement("canvas");
    var ctx = canvas.getContext("2d");
    if (!ctx) {
      return;
    }
    ctx.font = "800 100px 'Bricolage Grotesque', 'Segoe UI', system-ui, sans-serif";
    var avail = Math.max(120, w - 2 * g - 8);

    function sizeOf(t) {
      var ls = splitLines(t);
      var widest = 1;
      for (var i = 0; i < ls.length; i++) {
        widest = Math.max(widest, ctx.measureText(ls[i]).width);
      }
      var s = Math.max(
        26,
        Math.min((avail / widest) * 100, w * 0.115, (h * 0.28) / (ls.length * 0.92))
      );
      return { s: s, w: (widest * s) / 100, h: ls.length * 0.92 * s };
    }

    var qSized = questions.map(sizeOf);
    var aSized = answers.map(sizeOf);
    var all = qSized.concat(aSized);
    state.fit = {
      q: qSized.map(function (x) { return x.s; }),
      a: aSized.map(function (x) { return x.s; }),
      w: Math.max.apply(null, all.map(function (x) { return x.w; })),
      h: Math.max.apply(null, all.map(function (x) { return x.h; }))
    };
    state.w = w;
    state.h = h;

    var qIdx = state.faces.R % questions.length;
    var aIdx = state.faces.L % answers.length;
    headR.style.fontSize = state.fit.q[qIdx].toFixed(2) + "px";
    headL.style.fontSize = state.fit.a[aIdx].toFixed(2) + "px";

    var gInfo = geo(w, h, state.reduced);
    var cs = gInfo.charm;
    if (!state.reduced) {
      var safeStart = gInfo.maxAngle * 0.9;
      if (state.s.a1 > safeStart) state.s.a1 = safeStart;
      if (state.s.a1 < -safeStart) state.s.a1 = -safeStart;
      if (state.s.a2 > safeStart) state.s.a2 = safeStart;
      if (state.s.a2 < -safeStart) state.s.a2 = -safeStart;
    }
    boxEl.style.width = cs + "px";
    boxEl.style.height = (cs * 1.2167).toFixed(2) + "px";
    charmBtn.style.width = cs + "px";
    charmBtn.style.height = (cs * 1.2167).toFixed(2) + "px";
  }

  measure();
  updateFacesDom(true);
  renderCharmImage();

  if (document.fonts && document.fonts.load) {
    Promise.all([
      document.fonts.load("800 100px 'Bricolage Grotesque'"),
      document.fonts.load("600 16px Inter")
    ])
      .then(measure)
      .catch(function () {});
  }

  if (typeof ResizeObserver !== "undefined") {
    new ResizeObserver(measure).observe(root);
  } else {
    window.addEventListener("resize", measure);
  }

  var visible = true;
  if (typeof IntersectionObserver !== "undefined") {
    new IntersectionObserver(function (entries) {
      visible = entries[0] ? entries[0].isIntersecting : true;
    }).observe(root);
  }

  function localPoint(e) {
    var r = root.getBoundingClientRect();
    return [e.clientX - r.left, e.clientY - r.top];
  }

  function kick(dir, amount) {
    state.s.w1 += dir * amount;
    state.lastUser = performance.now();
  }

  function tugDir() {
    return state.s.w1 !== 0 ? Math.sign(state.s.w1) : -Math.sign(state.s.a1 || 1);
  }

  charmBtn.addEventListener("pointerdown", function (e) {
    if (!state.w) return;
    charmBtn.setPointerCapture(e.pointerId);
    var p = geo(state.w, state.h, state.reduced).p;
    var q = localPoint(e);
    var a = angleFrom(p, q);
    state.drag = {
      id: e.pointerId,
      to: a,
      hist: [[performance.now(), a]],
      moved: 0,
      x0: q[0],
      y0: q[1]
    };
    state.lastUser = performance.now();
  });

  charmBtn.addEventListener("pointermove", function (e) {
    var d = state.drag;
    if (!d || d.id !== e.pointerId) return;
    var gDrag = geo(state.w, state.h, state.reduced);
    var q = localPoint(e);
    var a = Math.max(-gDrag.maxAngle, Math.min(gDrag.maxAngle, angleFrom(gDrag.p, q)));
    d.to = a;
    d.moved = Math.max(d.moved, Math.hypot(q[0] - d.x0, q[1] - d.y0));
    var now = performance.now();
    d.hist.push([now, a]);
    while (d.hist.length > 2 && now - d.hist[0][0] > 90) {
      d.hist.shift();
    }
    state.lastUser = now;
  });

  function finishDrag(e) {
    var d = state.drag;
    if (!d || d.id !== e.pointerId) return;
    state.drag = null;
    state.lastUser = performance.now();
    if (d.moved < 6) {
      kick(tugDir(), 0.75);
      return;
    }
    var h0 = d.hist[0];
    var h1 = d.hist[d.hist.length - 1];
    var dt = (h1[0] - h0[0]) / 1000;
    if (dt > 0.008) {
      state.s.w1 = Math.max(-3.2, Math.min(3.2, (h1[1] - h0[1]) / dt));
    }
  }

  charmBtn.addEventListener("pointerup", finishDrag);
  charmBtn.addEventListener("pointercancel", finishDrag);

  root.addEventListener("pointermove", function (e) {
    if (state.drag || e.pointerType !== "mouse" || !state.w) return;
    var gInfo = geo(state.w, state.h, state.reduced);
    var L = gInfo.L;
    var p = gInfo.p;
    var q = localPoint(e);
    var prev = state.hover;
    var now = performance.now();
    state.hover = [q[0], q[1], now];
    if (!prev || now - prev[2] > 80) return;

    var a = state.s.a1;
    var c = Math.cos(a);
    var s = Math.sin(a);
    var along = (q[0] - p[0]) * s + (q[1] - p[1]) * c;
    var across = (q[0] - p[0]) * c - (q[1] - p[1]) * s;
    if (along < 0 || along > L * 1.08 || Math.abs(across) > 26) return;

    var mv = (q[0] - prev[0]) * c - (q[1] - prev[1]) * s;
    state.s.w1 += Math.max(-0.12, Math.min(0.12, (mv / L) * 1.6));
    state.lastUser = now;
  });

  charmBtn.addEventListener("keydown", function (e) {
    if (e.key === "ArrowLeft" || e.key === "ArrowRight") {
      e.preventDefault();
      kick(e.key === "ArrowLeft" ? -1 : 1, 0.6);
    } else if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      kick(tugDir(), 0.75);
    }
  });

  var last = performance.now();
  var acc = 0;

  function frame(now) {
    window.requestAnimationFrame(frame);
    var dtw = Math.min(0.05, (now - last) / 1000);
    last = now;
    var w = state.w;
    var h = state.h;
    var f = state.fit;
    if (!w || !h || !f || !visible) {
      return;
    }

    var gInfo = geo(w, h, state.reduced);
    var L = gInfo.L;
    var p = gInfo.p;
    var cs = gInfo.charm;
    var s = state.s;
    var t = (now - state.t0) / 1000;

    var cx = w / 2;
    var cy = h * 0.4;
    var zone = spanOf(p, cx - f.w / 2, cy - f.h / 2, cx + f.w / 2, cy + f.h / 2);
    var flipSpan = [
      Math.max(zone[0], -gInfo.maxAngle * 0.85),
      Math.min(zone[1], gInfo.maxAngle * 0.85)
    ];
    var copyAmp = Math.min(gInfo.maxAngle * 0.92, Math.max(-flipSpan[0], flipSpan[1]) + 0.03);
    var idle = now - state.lastUser > 3200 && !state.drag;
    var torque = 0;
    if (!state.reduced && !state.drag && state.autoplay && idle && t > 1.6) {
      torque = pumpTorque(s, copyAmp);
    }

    acc += dtw;
    var steps = 0;
    while (acc >= SWING.dt && steps < 40) {
      stepSwing(s, torque, state.drag ? state.drag.to : null, gInfo.maxAngle);
      acc -= SWING.dt;
      steps++;
    }
    if (steps >= 40) acc = 0;

    var a = s.a1;
    var hid = hiddenSide(a, flipSpan);
    var changed = false;
    if (hid === "L") {
      if (state.armed.L) {
        state.faces.L = (state.faces.L + 1) % answers.length;
        state.armed.L = false;
        changed = true;
      }
    } else {
      state.armed.L = true;
    }

    if (hid === "R") {
      if (state.armed.R) {
        state.faces.R = (state.faces.R + 1) % questions.length;
        state.armed.R = false;
        changed = true;
      }
    } else {
      state.armed.R = true;
    }

    if (changed) {
      state.charmIdx = (state.charmIdx + 1) % CHARMS.length;
      updateFacesDom(false);
      renderCharmImage();
    }

    var drop = state.reduced ? 1 : dropIn(t);
    var rl = L * drop;
    var rx = p[0] + rl * Math.sin(a);
    var ry = p[1] + rl * Math.cos(a);
    var poly = rightOfLine(p, a, w, h);

    if (poly.length) {
      var polyStr = poly
        .map(function (q) {
          return q[0].toFixed(2) + "px " + q[1].toFixed(2) + "px";
        })
        .join(",");
      faceR.style.clipPath = "polygon(" + polyStr + ")";
      faceR.style.webkitClipPath = "polygon(" + polyStr + ")";
    } else {
      faceR.style.clipPath = "polygon(0 0,0 0,0 0)";
      faceR.style.webkitClipPath = "polygon(0 0,0 0,0 0)";
    }

    shadeEl.style.height = (L + h * 2).toFixed(0) + "px";
    shadeEl.style.transform =
      "translate(" +
      p[0].toFixed(2) +
      "px," +
      p[1].toFixed(2) +
      "px) rotate(" +
      (-a).toFixed(5) +
      "rad) translateX(-100%)";

    var hx = -0.7 * Math.cos(a);
    var hy = 0.7 * Math.sin(a);
    [
      [ropeEl, 0, 0],
      [ropeShEl, 7, 11],
      [ropeHiEl, hx, hy]
    ].forEach(function (entry) {
      var ln = entry[0];
      var dx = entry[1];
      var dy = entry[2];
      ln.setAttribute("x1", (p[0] + dx).toFixed(2));
      ln.setAttribute("y1", (p[1] + dy).toFixed(2));
      ln.setAttribute("x2", (rx + dx).toFixed(2));
      ln.setAttribute("y2", (ry + dy).toFixed(2));
    });

    boxEl.style.transform =
      "translate(" +
      (rx - cs / 2).toFixed(2) +
      "px," +
      (ry - cs * 0.012).toFixed(2) +
      "px)";
    charmBtn.style.transform = "rotate(" + (-s.a2).toFixed(5) + "rad)";
  }

  window.requestAnimationFrame(frame);
});
