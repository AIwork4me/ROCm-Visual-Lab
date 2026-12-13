const cv = document.getElementById("art"),
  c = cv.getContext("2d", { alpha: false, willReadFrequently: true });
const N = "#132638",
  P = "#fff9e9",
  Y = "#ffda46",
  R = "#fb5639",
  B = "#3883fa",
  T = "#42d8b6",
  W = "#fffef7",
  L = "#aec6d3",
  D = "#213c50",
  C = "#846bef",
  o = 510;
let t = 0,
  err = [],
  M = null;
const pi = Math.PI,
  sin = Math.sin,
  cl = (x) => Math.min(1, Math.max(0, x)),
  ez = (x) => 1 - (1 - cl(x)) ** 3,
  inout = (x) => cl(x) ** 2 * (3 - 2 * cl(x)),
  pop = (x) => {
    x = cl(x) - 1;
    return 1 + 2.5 * x * x * x + 1.5 * x * x;
  },
  mix = (a, b, k) => a + (b - a) * k;
function group(x, y, k, r, fn) {
  if (k <= 0.001) return;
  c.save();
  c.translate(x, y);
  c.rotate(r);
  c.scale(k, k);
  fn();
  c.restore();
}
function fade(k, fn) {
  if (k <= 0) return;
  c.save();
  c.globalAlpha *= cl(k);
  fn();
  c.restore();
}
function paint(f, s, w, p) {
  if (f) {
    c.fillStyle = f;
    p ? c.fill(p) : c.fill();
  }
  if (s && w) {
    c.strokeStyle = s;
    c.lineWidth = w;
    p ? c.stroke(p) : c.stroke();
  }
}
function path(d, f, s = N, w = 6) {
  paint(f, s, w, new Path2D(d));
}
function box(x, y, w, h, r, f, s = N, l = 6) {
  c.beginPath();
  c.roundRect(x, y, w, h, r);
  paint(f, s, l);
}
function disc(x, y, r, f, s = N, w = 6) {
  c.beginPath();
  c.arc(x, y, r, 0, pi * 2);
  paint(f, s, w);
}
function line(x, y, a, b, s = N, w = 6) {
  c.beginPath();
  c.moveTo(x, y);
  c.lineTo(a, b);
  paint(null, s, w);
}
function txt(
  str,
  x,
  y,
  sz,
  col = N,
  max = 880,
  font = "Microsoft YaHei",
  align = "center",
  weight = 700,
) {
  str = "" + str;
  c.font = weight + " " + sz + 'px "' + font + '","Microsoft YaHei",sans-serif';
  c.textAlign = align;
  c.textBaseline = "middle";
  let wid = c.measureText(str).width;
  if (wid > max * 1.45) err.push([str, Math.round(wid), max]);
  c.fillStyle = col;
  c.fillText(str, x, y, max);
}
function mono(str, x, y, sz, col = N, max = 880, align = "center") {
  txt(str, x, y, sz, col, max, "Consolas", align);
}
function card(x, y, w, h, r, f = W, ds = 10) {
  box(x + ds, y + ds, w, h, r, N, N, 5);
  box(x, y, w, h, r, f, N, 7);
}
function star(x, y, r, f = Y) {
  group(x, y, r / 50, 0, () =>
    path("M0 -56 Q6 -7 48 0 Q6 6 0 56 Q-6 6 -48 0 Q-6 -7 0 -56Z", f, N, 5),
  );
}
function tag(x, y, s, w, f, sz = 42, rot = 0) {
  group(x, y, 1, rot, () => {
    card(-w / 2, -42, w, 84, 19, f, 6);
    txt(s, 0, 0, sz, N, w - 22);
  });
}
function fan(x, y, r) {
  group(x, y, r / 100, 0, () => {
    disc(0, 0, 100, N);
    disc(0, 0, 91, D, L, 3);
    for (let i = 0; i < 9; i++)
      group(0, 0, 1, (2 * pi * i) / 9 + t * 2, () =>
        path(
          "M-5 -13 Q-58 -49 -16 -84 Q13 -90 28 -77 Q-11 -51 9 -16Z",
          L,
          N,
          3,
        ),
      );
    disc(0, 0, 30, R, N, 5);
    disc(0, 0, 13, P, N, 3);
  });
}
function gpu(x, y, k = 1, rot = 0) {
  group(x, y, k, rot, () => {
    box(-256, -93, 510, 218, 19, N);
    box(-147, 122, 234, 32, 3, Y);
    for (let i = 0; i < 15; i++)
      line(-135 + i * 15, 131, -135 + i * 15, 151, N, 3);
    path("M-286 -138 H-262 V140 H-284 V-116 H-308 V-138Z", L);
    box(-260, -121, 522, 234, 22, R);
    path("M-221 -121 H105 L32 110 H-219Z", D);
    for (let i = 0; i < 3; i++)
      line(174 + i * 23, -93, 149 + i * 23, -27, N, 12);
    fan(-114, -6, 96);
    txt("AMD", 138, 57, 54, W, 165, "Bahnschrift");
    for (let y of [-83, -18, 47]) box(-286, y, 25, 38, 4, L, N, 4);
  });
}
function bot(x, y, k = 1, rot = 0, mood = "grin") {
  group(x, y + sin(4 * t) * 7, k, rot, () => {
    path(
      "M-86 81 Q-88 139 -109 147 L-124 187 H-42 L-35 135 H39 L43 187 H123 L111 154 L89 130 L80 72Z",
      D,
      N,
      10,
    );
    box(-114, 27, 226, 120, 30, Y, N, 9);
    box(-63, 83, 125, 39, 12, N);
    for (let i = 0; i < 3; i++)
      box(-39 + 31 * i, 94, 16, 17, 4, i == 2 ? T : W, null);
    for (let h of [-1, 1]) {
      box(h * 158 - 22, -52, 44, 84, 15, R, N, 9);
      disc(h * 130, 98, 31, L, N, 8);
    }
    let a = sin(t * 4) * 9;
    line(0, -94, a, -163, N, 12);
    disc(a, -168, 20, R, N, 8);
    box(-156, -114, 312, 191, 56, W, N, 10);
    box(-129, -88, 258, 135, 42, N, N, 5);
    let blink = (t + 0.35) % 3.1 > 2.94;
    for (let h of [-1, 1]) {
      let b = h * 57;
      if (blink) line(b - 18, -21, b + 18, -21, T, 11);
      else if (mood === "yay")
        path("M" + (b - 17) + " -14 q17 -36 34 0", null, T, 11);
      else {
        box(b - 13, -53, 26, 50, 13, T, null);
        disc(b + 4, -44, 6, W, null);
      }
      line(b + h * 30, 8, b + h * 45, 8, R, 8);
    }
    if (mood === "what") disc(0, 3, 12, Y, null);
    else path("M-20 -3 Q0 21 20 -3", null, Y, 7);
  });
}
function paper() {
  c.fillStyle = P;
  c.fillRect(0, 0, 1080, 1920);
  for (let i = 0; i < 1920; i += 54) {
    line(0, i, 1080, i, "#e9e6d9", 1.5);
    line(i, 0, i, 1920, "#e9e6d9", 1.5);
  }
  for (let j of [0, 1]) {
    c.save();
    if (j) {
      c.translate(1080, 0);
      c.scale(-1, 1);
    }
    for (let i = 0; i < 4; i++) {
      let x = 98 + i * 61,
        y = 1630 + i * 58;
      path(
        "M-10 " + (y - 80) + " H" + x + " l100 100 v220",
        null,
        "#d6d9ce",
        6,
      );
      disc(x + 100, y + 155, 10, P, "#c5cdbf", 5);
    }
    c.restore();
  }
  for (let i = 0; i < 3; i++)
    group(94 + i * 20, 149, 1, 0.28, () =>
      box(-7, -21, 14, 42, 2, i == 0 ? R : N, null),
    );
  txt("ROCm", 176, 152, 45, N, 155, "Bahnschrift", "left");
  line(316, 135, 316, 167, N, 3);
  txt("显卡实验室", 340, 151, 33, N, 200, "Microsoft YaHei", "left");
  mono("EP. " + M.ep, 873, 151, 36, N, 145);
  line(80, 208, 942, 208, N, 4);
  line(80, 208, 80 + 862 * cl(t / M.dur), 208, R, 10);
}
function title(s, sub, col = Y) {
  txt(s, o, 306, 78, N, 864);
  let w = Math.min(855, sub.length * 78 + 50);
  group(o, 418, 1, -0.023, () => {
    path("M" + -w / 2 + " -23 l" + w + " -6 l-18 58 l-" + w + " 5Z", col, null);
  });
  txt(sub, o, 406, 78, N, 864);
}
function screen(x, y, w, h) {
  card(x, y, w, h, 27, N, 11);
  box(x + 4, y + 3, w - 8, 66, [24, 24, 0, 0], D, null);
  [R, Y, T].forEach((z, i) => disc(x + 40 + i * 37, y + 34, 10, z, null));
  mono("PYTHON", x + w - 105, y + 36, 29, L, 159);
}
function travel(x1, y1, x2, y2, at = 0, col = T, num = 3) {
  line(x1, y1, x2, y2, N, 13);
  for (let i = 0; i < num; i++) {
    let p = ((t - at) * 0.74 + i / num + 500) % 1;
    disc(mix(x1, x2, p), mix(y1, y2, p), 11, col, N, 3);
  }
}
function spark(x, y, s = 1) {
  star(x, y, s * (35 + 6 * sin(t * 5)), Y);
  star(x + 43, y - 53, s * 16, T);
}
