// HIP Graph story. Keep every pose a pure function of the narration frame.
function arrow(x, y, ex, ey, col = N, size = 12) {
  line(x, y, ex, ey, col, size * 0.52);
  group(ex, ey, size / 12, Math.atan2(ey - y, ex - x), () =>
    path("M-13 -10 L3 0 L-13 10Z", col, col, 3),
  );
}

function latte(x, y, scale, fill) {
  group(x, y, scale, 0, () => {
    box(65, -47, 80, 87, 41, W, N, 9);
    box(69, -23, 53, 38, 19, P, N, 8);
    box(-145, 72, 290, 23, 13, "#9cbbde", N, 8);
    path("M-105 -67 H105 Q103 76 30 76 H-30 Q-103 76 -105 -67Z", W, N, 9);
    box(-103, -72, 206, 22, 11, "#98562e", N, 7);
    group(0, 6, 1, -0.23, () => {
      disc(0, 0, 32, T, N, 5);
      path("M-18 -6 Q-20 -22 0 -11 Q20 -22 18 -6 Q18 6 0 19 Q-18 6 -18 -6Z", N, null);
    });
    fade(fill, () => {
      for (let k = -1; k <= 1; k++) {
        group(45 * k, -105 + sin(t * 4 + k) * 8, 1, 0, () =>
          path("M0 0 C30 -23 -30 -38 0 -65", null, N, 9),
        );
      }
    });
  });
}

function barista(step, x, y, active) {
  group(x, y, 0.93 + 0.07 * active, 0, () => {
    const bean = "#ad613b";
    if (step === 0) {
      for (let j of [-1, 1])
        group(32 * j, j * 21, 1, j * 0.53 + 0.14 * sin(t * 6) * active, () => {
          box(-36, -55, 72, 110, 40, bean, N, 8);
          path("M-5 -48 C29 -23 -26 12 5 48", null, N, 7);
          path("M-22 -28 q-7 12 -5 22", null, "#ffcf99", 5);
        });
    } else if (step === 1) {
      box(-84, -76, 168, 44, 11, R, N, 7);
      disc(-51, -54, 9, Y, N, 4);
      box(-43, -32, 86, 26, 9, L, N, 6);
      line(36, -20, 89, -20, N, 13);
      for (let k of [-1, 1]) {
        const h = (t * 2.5 + k * 0.25) % 1;
        disc(k * 15, 8 + h * 36 * active, 7, bean, N, 3);
      }
      box(-49, 45, 98, 36, 10, W, N, 6);
      line(-34, 58, 34, 58, bean, 9);
    } else {
      group(0, -4, 1, 0.1 + 0.31 * active, () => {
        box(-50, -83, 94, 25, 5, T);
        path("M-65 -26 L-47 -59 H45 L66 -26 V80 H-65Z", W);
        path("M21 -26 L44 -56 L66 -27 V80 H21Z", T);
        line(-65, -26, 62, -26);
        path("M-21 -4 Q-65 49 -21 56 Q23 49 -21 -4Z", B);
      });
    }
  });
}

function recipe(items, together, show, finish, dt, first, second) {
  const pack = together ? inout(show) : 0;
  const since = together ? second : finish ? second : first;
  const progress = cl(since / (together || finish ? 1.68 : 2.25));
  const words = together ? "来杯拿铁！" : finish ? "第二杯，再说一次" : "第一杯拿铁";
  const y = 779;
  if (pack > 0) {
    fade(pack, () => {
      card(96, 573, 830, 392, 36, T);
      tag(o, 573, "拿铁配方", 317, Y, 46, -0.03);
    });
  }
  for (let i = 0; i < 3; i++) {
    const x = o + (i - 1) * mix(295, 264, pack);
    const pulse = Math.sin(Math.PI * cl(progress * 3 - i));
    const active = progress * 3 > i;
    if (i > 0 && pack > 0) {
      fade(pack, () => arrow(x - 151, y, x - 116, y, N, 14));
    }
    group(x, y - pulse * 20, 1 + 0.04 * pulse, 0, () => {
      card(-106, -140, 212, 282, 21, active ? Y : W, 6);
      barista(i, 0, -26, pulse);
      txt(items[i], 0, 93, 44, N, 180);
    });
  }
  bot(230, 1174, 0.73, -0.07, progress === 1 ? "yay" : "grin");
  group(796, 1188, 0.82 + 0.1 * pop(progress), 0, () => latte(0, 0, 1, progress));
  const speech = together && !finish ? "记住顺序" : words;
  group(o, 1067, 1, -0.04, () => {
    const w = Math.min(350, speech.length * 44 + 60);
    card(-w / 2, -48, w, 96, 30, W, 6);
    path("M-117 46 l-24 34 62 -34", W, N, 6);
    txt(speech, 0, 1, 44, N, w - 30);
  });
  if (progress === 1) spark(898, 1065, 0.8);
}

// The two curves come from byte-identical arrays checked by verify_graph.py.
function signal(pair, x, y, width, height, play, ink, rest) {
  const dx = width / pair.peaks.length;
  pair.peaks.forEach((v, i) => {
    const h = Math.max(1, v * height / 200);
    line(x + i * dx, y - h, x + i * dx, y + h,
      i < pair.peaks.length * play ? ink : rest, Math.max(2, dx * 0.7));
  });
}

// A 3:4 feed cover, with the same lockup inside the vertical opening shot.
function graphCover(copy, opening = false) {
  const [topic, benefit, result, lead, question, source] = copy;
  const dark = "#111d34", hot = "#fa432c", gold = "#ffe535";
  const cx = 540, cy = cv.height / 2;
  c.fillStyle = hot;
  c.fillRect(0, 0, 1080, cv.height);
  group(cx, cy, 1, 0, () => {
    for (let i = 0; i < 28; i++) {
      group(0, 0, 1, (i * 2 * pi) / 28, () => {
        path("M-6 -40 L-140 -1500 L60 -1500Z", "#ff6234", null);
      });
    }
    fade(0.33, () => {
      for (let y = -1000; y <= 1000; y += 22)
        for (let x = -540; x < 540; x += 22) {
          const r = cl((Math.abs(x) - 242) / 310) * 8;
          if (r > 1) disc(x + (y % 44 ? 10 : 0), y, r, "#ad1633", null);
        }
    });
  });
  function lettering(str, x, y, size, width, color, stroke, extra, face = "Microsoft YaHei") {
    group(x, y, 1, 0, () => {
      c.font = '900 ' + size + 'px "' + face + '", "Microsoft YaHei"';
      if (face === "Impact") c.letterSpacing = "12px";
      c.textAlign = "center";
      c.textBaseline = "alphabetic";
      const box = c.measureText(str);
      c.scale(width / box.width, 1);
      const h = (box.actualBoundingBoxAscent - box.actualBoundingBoxDescent) / 2;
      c.strokeStyle = dark;
      c.lineWidth = stroke;
      if (color !== dark) c.strokeText(str, 0, h + 15);
      c.strokeText(str, 0, h);
      if (extra) {
        c.strokeStyle = color;
        c.lineWidth = extra;
        c.strokeText(str, 0, h);
      }
      c.fillStyle = color;
      c.fillText(str, 0, h);
    });
  }
  const scale = opening ? 0.88 + 0.022 * ez(t / 1.4) : (cv.height === 1440 ? 1 : 0.97);
  group(cx, opening ? 759 : cy, scale, 0, () => {
    group(0, -540, 1, -0.047, () => {
      box(-305 + 8, -93 + 11, 610, 186, 96, dark, dark, 11);
      box(-305, -93, 610, 186, 96, gold, dark, 11);
      lettering(topic, 0, 0, 135, 462, dark, 4, 0);
      for (let side of [-1, 1]) {
        [35, 83, 124, 66, 32].forEach((h, i) => {
          const x = side * (346 + 28 * i);
          const size = h * (opening ? 0.88 + 0.19 * sin(9 * t + i) : 1);
          line(x, -size/2, x, size/2, dark, 24);
          line(x, -size/2, x, size/2, W, 12);
        });
      }
    });
    group(0, -307, 1, -0.055, () =>
      lettering(benefit, 0, 0, 192, 861, "#fffef3", 30, 5));
    group(0, -6, 1 + (opening ? 0.025 * sin(pi * cl(t * 2)) : 0), -0.062, () => {
      c.transform(1, 0, -0.095, 1, 0, 0);
      lettering(result, 2, -12, 327, 925, gold, 32, 2, "Impact");
    });
    star(-434, -136, 62, W);
    star(452, 91, 56, W);
    star(487, 22, 21, gold);
    group(-251, 378, 0.988, -0.09, () => {
      bot(0, 0, 1, -0.05, "yay");
      path("M-164 -22 V-44 Q-164 -155 0 -155 Q164 -155 164 -44 V-22", null, dark, 27);
      path("M-164 -22 V-44 Q-164 -155 0 -155 Q164 -155 164 -44 V-22", null, "#57eed4", 13);
      for (const side of [-1, 1]) {
        box(161 * side - 24, -60, 48, 101, 20, T, dark, 9);
        line(165 * side, -40, 165 * side, 20, W, 6);
      }
      group(-113, 89, 1, -0.38, () => {
        line(0, -4, 0, 102, dark, 25);
        line(-49, 105, 49, 105, dark, 23);
        path("M-72 -55 V-33 Q-72 26 0 26 Q72 26 72 -33 V-55", null, dark, 14);
        box(-50, -132, 100, 137, 49, "#c6e9fa", dark, 10);
        for (let j = 0; j < 4; j++) line(-33, -95 + 20*j, 19, -95 + 20*j, dark, 9);
        line(32, -81, 32, -56, W, 8);
      });
    });
    group(209, 375, 1, -0.04, () => {
      box(-253, -159, 537, 348, 71, dark, dark, 10);
      box(-262, -176, 537, 348, 71, W, dark, 12);
      path("M-255 -56 L-306 -2 L-255 24", W, dark, 12);
      line(-258, -48, -258, 18, W, 17);
      box(-212, 36, 431, 86, 10, gold, null);
      txt(lead, 7, -83, 119, dark, 440);
      txt(question, 28, 66, 100, dark, 486);
    });
    if (!opening) {
      box(-454, 589, 908, 83, 43, dark, null);
      txt(source, 0, 629, 41, W, 846);
    }
  });
}

function graphShot(b, dt, cover, show, finish) {
  const [kind, a, h] = b.art;
  if (!["计时","派发","咖啡","配方","回放","调度","测速","校验","边界"].includes(kind)) return false;
  const age = (name, fallback) => dt -
    ((b.events.find(e => e.action === name)?.at ?? (b.start + fallback * (b.end - b.start))) - b.start) / 48000;
  const first = age("reveal", 0.27), second = age("result", 0.65);
  const g = ez(show), u = ez(finish);

  title(b.scene.title, b.title, ["配方","调度","校验"].includes(kind) ? T : Y);

  if (kind === "计时") {
    card(95, 536, 828, 458, 35, N);
    txt("技术稿  /  热态生成耗时中位数", o, 609, 43, W);
    [a, h].forEach((s, j) => {
      const y = 710 + j * 158, ratio = +s / Math.max(+a, +h);
      const k = j ? u : 0.05 + 0.95 * inout((dt + 0.05) / Math.max(0.5, dt - first));
      txt(j ? "HIP Graph · F4" : "官方基线", 155, y, 48, W, 365, "Microsoft YaHei", "left");
      mono(k ? s + " s" : "?", 855, y, 69 + (j ? 0 : 7 * sin(pi * show)), j ? T : Y, 365, "right");
      box(155, y + 48, 701, 32, 16, D, null);
      if (k) box(155, y + 48, 701 * ratio * k, 32, 16, j ? T : Y, null);
    });
    gpu(334, 1163, 0.74, -0.08);
    bot(748, 1163, 0.75, 0.09, "what");
    spark(901, 1074, 0.69);
    txt("Qwen3-TTS   /   RX 7900 XTX", o, 1350, 44, N, 827, "Bahnschrift");
  }

  if (kind === "派发") {
    const z = ez((dt - 1.45) / 0.86);
    card(96, 550, 826, 276, 26, N);
    signal(b.pair, 144, 699, 738, 172, cl(dt / 2.2), T, L);
    const x = 144 + 738 * 48 / b.pair.peaks.length;
    const dx = mix(735, 13, z);
    box(mix(144, x - 5, z), 590, dx, 204, 4, null, Y, 6);
    fade(z, () => {
      line(x, 797, 163, 912, N, 4);
      line(x + 7, 797, 850, 912, N, 4);
      card(137, 894, 750, 227, 20, W, 8);
      txt("1 帧  =  " + a, o, g ? 955 : 1005, g ? 56 : 73, N);
      if (g) for (let j = 0; j < 16; j++) {
        const on = j < 16 * ez((first + 1 / 30) / 0.94);
        box(175 + j * 42.2, 1022, 33, 62, 7, on ? (j === 0 ? Y : T) : P, N, 4);
      }
    });
    if (!z) txt("Qwen3-TTS  /  语音波形", o, 1002, 51);
    if (finish) {
      tag(230, 1260, "CPU", 206, Y, 53);
      tag(796, 1260, "GPU", 206, T, 53);
      for (let i = 0; i < 7; i++) {
        const dx = (second * 0.63 + i / 7) % 1;
        box(361 + dx * 285, 1242, 32, 39, 7, R, N, 4);
      }
    } else if (g) tag(o, 1253, h, 594, Y, 53, -0.025);
  }

  if (kind === "咖啡" || kind === "配方")
    recipe(b.art.slice(1), kind === "配方", show, finish, dt, first, second);

  if (kind === "回放") {
    const z = ez((dt - 1.4) / 0.85);
    const advance = Math.max(0, second - 0.9);
    const cycle = (advance % 2.2) / 2.2;
    card(96, 573, 830, 392, 36, T);
    tag(o, 573, z < 0.5 ? "拿铁配方" : (finish ? h : a) + "  /  HIP Graph", 547, Y, 46, -0.03);
    for (let i = 0; i < 3; i++) {
      const x = o + (i - 1) * 264;
      const active = finish && cl(cycle * 3.5 - i);
      if (i > 0) arrow(x - 153, 779, x - 114, 779, N, 15);
      card(x - 104, 646, 208, 266, 21, active ? Y : W, 6);
      if (z < 1) group(x, 780, 1 - z, 0, () => barista(i, 0, 0, 1));
      if (z) group(x, 769, z, 0, () => {
        for (let n = 0; n < 9; n++)
          box(-60 + (n % 3) * 43, -82 + Math.floor(n / 3) * 43, 34, 34,
            7, n < 9 * (active || cl(first * 2 - i)) ? B : L, N, 3);
        txt("运算 " + "ABC"[i], 0, 89, 42);
      });
    }
    if (!finish) {
      latte(249, 1233, 0.77, 1);
      arrow(415, 1191, 580, 1191);
      gpu(759, 1201, 0.55, 0.05);
      if (show) tag(o, 1048, "连线表示先后依赖", 497, Y, 43);
    } else {
      arrow(o, 1156, o, 995, N, 15);
      disc(o, mix(1144, 1015, cl(second / 0.97)), 21, Y);
      tag(o, 1226, "新数据  ·  第 n + " + (1 + Math.floor(advance / 2.2)) + " 帧", 675, Y, 52);
    }
  }

  if (kind === "调度") {
    const compress = inout(show);
    card(98, 554, 822, 600, 28, W);
    txt("CPU   /   " + (show ? h : a), o, 632, 51);
    for (let i = 0; i < 10; i++) {
      const x = 178 + i * 74;
      const from = mix(x, o, compress);
      line(from, 797, x, 919, show ? "#89aaa9" : L, 5);
      if (!finish) {
        const p = (dt * 1.1 + (1 - compress) * (1 - i / 10)) % 1;
        disc(mix(from, x, p), mix(797, 920, p), 10, R, N, 3);
      }
      if (compress < 1) box(from - 23, 717, 46, 78, 11, Y, N, 5);
      const pulse = sin(pi * cl(((Math.max(0, second) % 2.65) * 5 - i) / 1.65));
      box(x - 30, 928 - pulse * 20, 60, 89 + 20 * pulse, 11, pulse > 0.1 ? Y : T, N, 5);
    }
    if (show) group(o, 754, pop(show), 0, () =>
      tag(0, 0, "1 次 replay", 417, Y, 54));
    txt("GPU   /   执行相同的运算", o, 1087, 49);
    if (finish) tag(o, 1264, "省下 CPU 重复调度", 694, T, 55, -0.029);
    else txt("提交方式示意", o, 1264, 43);
  }

  if (kind === "测速") {
    gpu(293, 663, 0.63, -0.06);
    txt("RX 7900 XTX", 707, 628, 60, N, 440, "Bahnschrift");
    txt("Windows  ·  ROCm", 707, 704, 41, N, 423, "Bahnschrift");
    card(101, 812, 816, 393, 36, N);
    txt("VoiceDesign  /  配对加速比中位数", o, 881, 40, W);
    [a, h].forEach((s, j) => {
      const y = 1001 + 122 * j;
      const v = cover ? 1 : ez((first - 0.58 * j) / 0.61);
      txt(j ? "技术稿" : "短稿", 241, y, 47, W);
      if (v) box(350, y - 24, 241 * v * (+s / Math.max(+a, +h)), 48, 14, j ? T : Y, null);
      mono(v ? s + "×" : "?", 738, y, 58, j ? T : Y, 242);
    });
    if (u) group(o, 1303, pop(finish), -0.026, () =>
      tag(0, 0, "几何平均  " + Math.sqrt(+a * +h).toFixed(2) + "×", 620, Y, 59));
    else txt("对照  /  官方 SDPA MATH", o, 1307, 42);
  }

  if (kind === "校验") {
    const data = b.pair;
    const k = cl((dt + 0.1) / 3.7);
    const pcm = ez((first - 1.05) / 0.42);
    card(96, 555, 825, 528, 32, N);
    for (let i = 0; i < 2; i++) {
      const y = 619 + i * 249, ink = i ? T : Y;
      txt(i ? "HIP Graph" : "官方基线", 155, y, 45, ink, 402, "Microsoft YaHei", "left");
      mono(pcm ? "PCM" : "Codec Tokens", 845, y, 37, W, 331, "right");
      if (!pcm) {
        data.tokens.slice(0, 5).forEach((n, j) => {
          const v = j < k * 5;
          const x = 212 + j * 149;
          box(x - 64, y + 67, 128, 94, 12, show ? ink : D, null);
          mono(v ? n : "·", x, y + 118, 46, show ? N : W, 115);
        });
      } else {
        const play = cl((first - 1.05) / 2.3);
        signal(data, 153, y + 115, 716, 150, play, ink, L);
        line(153 + 716 * play, y + 30, 153 + 716 * play, y + 199, W, 4);
      }
    }
    if (!finish) {
      txt(pcm ? "演示样本  ·  " + data.count.toLocaleString("en-US") + " 个采样点" : "同一段文字  ·  同一个随机种子", o, 1198, 45);
      tag(o, 1306, pcm ? "差异采样点  0" : show ? "编码完全一致" : "能对得上吗？", 600, T, 52, -0.025);
    } else {
      group(o, 1204, 0.92 + 0.08 * pop(finish), -0.01, () =>
        tag(0, 0, a + " / " + h + "  逐位一致", 722, Y, 65));
      txt("正式实验  ·  4 个场景  ×  15 对", o, 1322, 44);
    }
  }

  if (kind === "边界") {
    const rows = 7;
    card(95, 550, 826, 479, 34, W);
    txt("超长稿  /  生成的语音帧数", o, 633, 48);
    [a, h].forEach((s, j) => {
      const y = 775 + 138 * j;
      txt(j ? "F4 回放" : "官方基线", 263, y, 48);
      for (let i = 0; i < rows; i++) {
        const k = ez(dt * 1.33 - i * 0.13);
        box(405 + i * 31, y - 41 * k, 21, 82 * k, 5, j ? T : Y, N, 4);
      }
      mono(!j || g ? s : "?", 748, y, 72, j && g ? "#cf391e" : N, 274);
    });
    if (!u) {
      bot(255, 1202, 0.77, -0.06, "what");
      tag(650, 1199, g ? "输出不一致" : "还一样吗？", 458, g ? "#ff9a78" : T, 56, 0.025);
    } else {
      tag(o, 1154, "①  测了多长的稿？", 714, Y, 57, -0.023);
      tag(o, 1301, "②  逐位比过吗？", 714, T, 57, 0.016);
    }
  }
  return true;
}
