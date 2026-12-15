// Shared by the interactive player, cover and deterministic offline renderer.
function drawShot(b, i, sample, cover) {
  const [type, a, h, z, f] = b.art;
  const dt = (sample - b.start) / 48000;
  const dur = (b.end - b.start) / 48000;
  const seen = [];
  function cue(action, fraction, seconds = 0.48) {
    const e = b.events.find((e) => e.action === action);
    const elapsed = e ? (sample - e.at) / 48000 : dt - dur * fraction;
    const progress = cover
      ? 1
      : elapsed < 0
        ? 0
        : cl((elapsed + 1 / 30) / seconds);
    if (e && progress > 0) seen.push(e.id);
    return progress;
  }
  cue("boundary", 0);
  const show = cue("reveal", 0.27),
    finish = cue("result", 0.65);
  const g = ez(show),
    u = ez(finish);
  if (graphShot(b, dt, cover, show, finish)) return seen;
  if (tourShot(b, dt, show, finish)) return seen;
  title(b.scene.title, b.title, i % 2 ? T : Y);
  if (type === "提问") {
    group(o, 732 + sin(t * 2) * 6, 1, -0.036, () => {
      card(-379, -137, 758, 274, 34, N);
      mono(
        i === 0 || g || cover ? a : "?",
        0,
        4,
        Math.min(160, 1160 / a.length),
        Y,
        690,
      );
      line(-270, 93, -270 + 540 * g, 93, R, 10);
    });
    if (i === 0) gpu(375, 1104, 0.97, -0.095 + 0.025 * sin(3 * t));
    else {
      travel(289, 879, 289, 982);
      card(119, 984, 340, 222, 28, T);
      mono("?", 288, 1102, 163);
    }
    bot(766, 1070, 0.96, -0.13 + 0.04 * sin(3 * t), "what");
    tag(
      502,
      1301,
      h,
      Math.max(439, Math.min(806, 60 * h.length + 70)),
      Y,
      49,
      -0.025,
    );
    group(863, 586, 1 + 0.06 * sin(t * 4), 0.14, () => {
      disc(0, 0, 79, T);
      mono("?", 0, 9, 119);
    });
    spark(122, 924, 0.75);
  }
  if (type === "实测") {
    screen(86, 538, 841, 479);
    const lines = [a, h, z];
    for (const [n, str] of lines.entries()) {
      let v = cover ? 1 : cl((dt - n * 0.65) / 0.62);
      mono(
        str.slice(0, Math.ceil(v * str.length)),
        133,
        685 + n * 115,
        58,
        [W, Y, T][n],
        742,
        "left",
      );
    }
    gpu(314, 1186, 0.69, -0.05);
    group(733, 1176, 0.92 + 0.08 * g, 0.03, () => tag(0, 0, f, 411, T, 43));
    spark(892, 1065, 0.5);
  }
  if (type === "格子") {
    let n = Number(h),
      old = M.beats[i - 1]?.art;
    let prev = old?.[0] === "格子" ? Number(old[2]) : 0;
    let w = Math.min(162, 728 / Math.max(n, prev)),
      count = Math.max(n, prev);
    let move = prev ? ez(cl(dt / 0.9)) : ez(cl(dt / 0.55));
    const countCue = n === 4 && M.subs.find(s => s.beat === b.id && s.text === "一、二、三、四");
    group(o, 633, 1, -0.04, () => tag(0, 0, a, 390, n > 2 ? "#89bbff" : T, 66));
    for (let j = 0; j < count; j++) {
      let end = o + (j - (n - 1) / 2) * w;
      let x = prev ? mix(o + (j - (prev - 1) / 2) * w, end, move) : end;
      const countAt = countCue ? (sample - countCue.at) * 4 / (countCue.end - countCue.at) - j : -1;
      const lift = countAt > 0 && countAt < 1 ? sin(pi*countAt) : 0;
      group(x, 864 - 33 * lift, j >= n ? 1 - move : move * 0.15 + 0.85, 0, () => {
        const size = w - 12;
        card(-size / 2, -85, size, 170, 19, lift ? Y : n > 2 ? "#89bbff" : T, 6);
        for (let m = 0; m < 8; m++) {
          let s = (size - 16) / 4;
          box(
            -size / 2 + 8 + (m % 4) * s,
            -49 + Math.floor(m / 4) * 50,
            s - 4,
            42,
            5,
            Math.floor(dt * 5) % 8 === m ? Y : N,
            null,
          );
        }
      });
    }
    fade(g, () => {
      let dx = (n * w) / 2;
      path("M" + (o - dx) + " 987 v25 h" + dx * 2 + " v-25", null, N, 6);
      txt(n + " B", o, 1068, 63);
    });
    if (u)
      group(o, 1223, pop(finish), -0.02, () => {
        tag(0, 0, z, 707, Y, 66);
        spark(380, -50, 0.6);
      });
    else txt("1 格 = 1 字节 = 8 比特", o, 1218, 52, N, 755);
  }
  if (type === "数轴") {
    let start = 200,
      end = 820,
      mid = mix(start, end, (Number(h) - Number(a)) / (Number(z) - Number(a))),
      dest = Number(f) === Number(a) ? start : end;
    let pos = mix(mid, dest, inout(finish));
    line(100, 947, 917, 947, N, 9);
    path("M898 923 l30 24 -30 24", null, N, 8);
    for (let [x, label] of [
      [start, a],
      [end, z],
    ]) {
      let focus = dest === x && u > 0;
      let lift = x === end ? show : cl((dt - 0.65) / 0.52);
      line(x, 900, x, 991, N, 10);
      group(x, 1084, 1 + 0.09 * sin(pi * lift), 0, () =>
        tag(
          0,
          0,
          lift > 0 ? label : "?",
          236,
          focus ? Y : lift > 0 ? T : W,
          63,
        ),
      );
    }
    if (show) line(start, 887, mix(start, end, g), 887, R, 5);
    else disc(start, 947, 15 + 7 * sin(dt * 5), Y);
    if (u < 1) {
      for (let j = 0; j < 6; j++)
        line(mid, 738 + j * 34, mid, 752 + j * 34, R, 6);
      disc(mid, 946, 12 + 6 * sin(5 * dt), R);
    }
    group(pos, 666 + 183 * u, 1, -0.025, () => {
      tag(0, 0, h, 231, Y, 65);
      path("M-20 62 H20 L0 88Z", N);
    });
    txt(u === 1 ? h + "  →  " + f : "相邻的可表示值", o, 1260, 61);
  }
  if (type === "步幅") {
    // Show two consecutive logical rows reading from storage.
    const cells = [a, h, z];
    for (let j = 0; j < 2; j++) {
      const v = j ? finish : show,
        y = 590 + 385 * j;
      tag(295, y, j ? "expand" : "repeat", 320, j ? T : Y, 52);
      txt(v ? (j ? "换行 +0" : "换行 +3") : "换行 +?", 713, y, 52);
      const left = 153,
        step = 119;
      for (let k = 0; k < (j ? 3 : 6); k++) {
        const x = left + step * k;
        box(x, y + 91, step - 8, 112, 14, k < 3 ? "#ccf5ef" : "#ffecae");
        mono(cells[k % 3], x + 55, y + 150, 57, N, 88);
      }
      const dx = left + (j ? 0 : 3 * step * inout(v));
      box(dx - 9, y + 80, step * 3 + 10, 133, 17, null, R, 8);
      if (v) {
        const x = dx + step * 1.5 - 4;
        path("M" + x + " " + (y + 225) + " l-22 28 h44 Z", R, null);
        txt(j ? "仍读同一行" : "读下一行", x, y + 290, 45);
      }
      if (j && v) {
        for (let m = 0; m < 3; m++) {
          let py = y + 94 + m * 46;
          line(552, py, 643, py, N, 5);
          disc(638 - ((dt * 1.6) % 1) * 81, py, 10, R);
          txt(["第 1 行", "第 2 行", "第 … 行"][m], 765, py, 35);
        }
      }
    }
  }
  if (type === "对比") {
    for (let j = 0; j < 2; j++) {
      const v = j ? finish : show;
      group(o, 677 + 301 * j, 0.96 + 0.04 * pop(v), j ? 0.02 : -0.02, () => {
        card(-389, -118, 778, 236, 27, v ? (j ? T : Y) : W);
        mono(v ? (j ? h : a) : "···", 0, 9, 86, N, 725);
      });
    }
    bot(516, 1228, 0.61, 0.07 * sin(3 * t), u ? "yay" : "what");
    spark(280, 1235, 0.75);
  }
  if (type === "总结" || type === "流程") {
    for (let [j, s] of [a, h, z].entries()) {
      const v = [cl(dt / 0.5), show, finish][j];
      let y = 654 + 239 * j;
      card(110, y - 91, 793, 182, 28, v ? [T, "#99bfff", Y][j] : W);
      disc(197, y, 48, N);
      mono("0" + (j + 1), 197, y + 4, 43, W);
      txt(s, 558, y, 53, N, 590);
      if (v)
        group(868, y - 78, pop(v), -0.12, () => {
          disc(0, 0, 44, N);
          path("M-19 0 l14 16 26 -34", null, W, 10);
        });
      if (type === "流程" && j < 2) travel(o, y + 105, o, y + 144, 0, T, 1);
    }
  }
  return seen;
}
function renderAt(frame, cover = false) {
  const sample = frame * 1600;
  t = frame / 30;
  err = [];
  c.lineCap = "round";
  c.lineJoin = "round";
  paper();
  let i = Math.max(
      0,
      M.beats.findLastIndex((b) => sample >= b.start),
    ),
    b = M.beats[i];
  let alpha = cover ? 1 : ez((sample - b.start) / 15000);
  let seen = [];
  // The first 1.5 seconds use the actual poster under the opening narration.
  const hook = i === 0 && b.poster;
  const cut = hook ? Math.min(
    1.5,
    (b.end - b.start) / 48000,
    ...b.events.filter(e => e.action !== "boundary").map(e => (e.at - b.start) / 48000),
  ) : 0;
  if (hook && (cover || t < cut)) {
    // Ease into the first chart over the last half-second, before its first cue.
    const phase = cover ? 0 : cl(1 - (cut - t) / Math.min(0.5, cut));
    seen = b.events.filter(e => e.action === "boundary" && e.at <= sample).map(e => e.id);
    if (b.art[0] === "开箱") {
      graphCover(b.poster, phase, true);
      unpack(b, t, 0, 0, phase);
    } else {
      const timer = b.art[0] === "计时";
      fade(timer ? 1 : 1 - inout(phase), () => graphCover(b.poster, phase));
      if (timer) {
        // Only the labels change. The card and the robot never leave the frame.
        graphShot(b, t, false, 0, 0, phase);
      } else {
        fade(inout((phase - 0.58) / 0.42), () => {
          seen = drawShot(b, i, sample, false);
        });
      }
    }
  } else group(o, 916, 0.94 + 0.06 * alpha, 0, () =>
    group(-o, -916, 1, 0, () => {
      seen = drawShot(b, i, sample, cover);
    }),
  );
  let sub = M.subs.find((a) => sample >= a.at && sample < a.end);
  if (sub && !cover) {
    const lines = sub.text.split("|");
    let h = lines.length === 2 ? 168 : 112;
    box(72, 1470 - h / 2, 884, h, 25, N, null);
    lines.forEach((l, j) =>
      txt(l, o, 1470 + (j - (lines.length - 1) / 2) * 69, 54, W, 845),
    );
  }
  return { beat: b.id, sub: sub?.id, seen, err };
}
