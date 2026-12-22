const $ = (id) => document.getElementById(id),
  audio = $("sound"),
  track = $("tracks"),
  pen = track.getContext("2d");
let version = null,
  ix = 0,
  repeat = false,
  busy = false,
  edits = {},
  undo = [],
  shown = -1;
let listenUntil = null;
function notify(msg, bad = false) {
  $("notice").hidden = !msg;
  $("notice").textContent = msg;
  $("notice").className = bad ? "bad" : "";
  const line = bad && /(?:第 |episode\.md:)(\d+)/.exec(msg);
  if (line) {
    const go = document.createElement("button");
    go.textContent = "定位第 " + line[1] + " 行";
    go.onclick = () => focusLine(+line[1]);
    $("notice").append(" ", go);
  }
}
const fail = (e) => notify(String(e.message || e), true);
window.onunhandledrejection = (e) => fail(e.reason);
let rawText = {};
function focusLine(n) {
  tab("edit");
  const el = $("script"), lines = el.value.split("\n");
  const start = lines.slice(0,n-1).reduce((k,s) => k+s.length+1,0);
  el.focus();
  el.setSelectionRange(start, start + (lines[n-1]?.length || 0));
  const mirror = el.cloneNode(false);
  mirror.removeAttribute("id");
  mirror.className = "measureLines";
  mirror.style.width = el.clientWidth+"px";
  mirror.value = lines.slice(0,n).join("\n");
  document.body.append(mirror);
  el.scrollTop = Math.max(0, mirror.scrollHeight - el.clientHeight / 2);
  mirror.remove();
}
function displayVoice() {
  const fixed = $("profile").value === "engineer-v1";
  $("fixed").hidden = !fixed;
  $("custom").hidden = fixed;
  $("voiceName").textContent = $("profile").selectedOptions[0].text;
}
$("profile").onchange = () => {
  displayVoice();
  $("voice").oninput();
};
function value(k) {
  if (k === "voice" && $("profile").value === "engineer-v1")
    return $("profile").selectedOptions[0].text;
  const a = $(k).value;
  return rawText[k]?.replace(/\r\n?/g, "\n") === a ? rawText[k] : a;
}
const values = () => ({
  script: value("script"),
  voice: value("voice"),
  profile: value("profile"),
  dictionary: value("dictionary"),
  previous: version?.id || "",
});
const dirty = () =>
  version &&
  ["script", "voice", "dictionary", "profile"].some((k) => value(k) !== version[k]);
const changed = () =>
  JSON.stringify(edits) !== JSON.stringify(M?.offsets || {});
const media = (name) => "/media/" + version.id + "/" + name;
const time = (s) =>
  String(Math.floor(s / 60)).padStart(2, "0") +
  ":" +
  String(Math.floor(s % 60)).padStart(2, "0");
async function api(url, body) {
  const res = await fetch(
    url,
    body
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body),
        }
      : { cache: "no-store" },
  );
  const r = await res.json();
  if (!res.ok)
    throw Error(
      typeof r.detail === "string" ? r.detail : "请求格式不符合分镜标准",
    );
  return r;
}
function tab(name) {
  pausePrevious();
  for (const k of ["edit", "inspect", "release"]) {
    $(k).setAttribute("aria-pressed", k === name);
    $(k + "box").hidden = k !== name;
  }
  if (name === "edit" || stopAfterIntro !== null) audio.pause();
  stopIntro();
  if (name === "release") {
    audio.pause();
    presentPost();
    showAudit();
  }
  screenMode();
  if (M && !dirty()) paintTracks(Math.max(0, shown) * 1600);
}
function disable() {
  const locked = busy || !M || dirty();
  for (let id of [
    "inspect",
    "release",
    "repair",
    "loop",
    "save",
    "render",
    "prev",
    "next",
    "play",
    "jump",
    "left",
    "right",
    "undo",
    "reset",
    "cue",
    "where",
  ])
    $(id).disabled = locked;
  for (let id of [
    "script",
    "samples",
    "voice",
    "dictionary",
    "profile",
    "inVoice",
    "inDict",
    "history",
    "insert",
    "import",
    "check",
    "pick", "choose", "assist","restoreDraft","simulate","feedView","audit",
    "new",
    "all",
    "record",
    "revise",
    "editCover",
    "opening",
    "build",
    "edit",
  ])
    $(id).disabled = busy;
  for (let el of $("list").children) el.disabled = locked;
  $("release").disabled = busy || changed();
  $("render").disabled = locked || changed() || !!version?.qa;
  $("compress").disabled = locked || changed() || !version?.delivery;
  $("save").disabled = locked || !changed();
  $("undo").disabled = locked || !undo.length;
  $("repair").disabled = $("retake").disabled = locked || changed();
  for (const id of ["listenLine","listenJoin","listenOld","returnOld"]) $(id).disabled = locked;
  screenMode();
  $("state").textContent = dirty()
    ? "稿件有改动 · 请生成预览"
    : M
      ? M.beats.length +
        " 镜　/　" +
        M.dur.toFixed(1) +
        " 秒　/　" +
        (changed() ? "调整待保存" : version.qa ? "已导出 · 待审阅" : "待试听")
      : "先看封面与文案 · 未录音";
}
function paintTracks(sample) {
  const w = track.clientWidth || 950,
    h = 122;
  if (track.width !== 2 * w) track.width = 2 * w;
  pen.setTransform(2, 0, 0, 2, 0, 0);
  pen.clearRect(0, 0, w, h);
  if (!M || dirty()) return;
  const X = (s) => 58 + ((w - 66) * s) / M.samples;
  pen.font = "12px Microsoft YaHei";
  ["波形", "分镜", "字幕", "锚点", "动画"].forEach((text, i) => {
    pen.fillStyle = "#586578";
    pen.fillText(text, 3, 17 + i * 24);
    pen.fillStyle = "#eef1f2";
    pen.fillRect(58, 4 + i * 24, w - 66, 19);
  });
  pen.fillStyle = "#20776a";
  M.wave.forEach((v, i) =>
    pen.fillRect(X(i * 1600), 13 - v * 10, 1, 1 + v * 20),
  );
  function band(start, end, y, fill, label) {
    let width = Math.max(1, X(end) - X(start) - 1);
    pen.fillStyle = fill;
    pen.fillRect(X(start), y, width, 19);
    if (width > 42 && label) {
      pen.fillStyle = "#14364d";
      pen.fillText(label, X(start) + 5, y + 14);
    }
  }
  M.beats.forEach((b, i) => {
    band(
      b.start,
      b.end,
      28,
      sample >= b.start && sample < b.end ? "#ffda46" : "#d7e7ef",
      b.id.replace(".B", "·"),
    );
    b.events.forEach((e) => {
      band(e.anchor, e.anchor + 1, 76, "#653dab");
      band(e.at, Math.min(b.end, e.at + 24000), 100, "#ec6448");
    });
  });
  M.subs.forEach((s) => band(s.at, s.end, 52, "#a7ddcb"));
  pen.fillStyle = "#bb371a";
  pen.fillRect(X(sample) - 1, 0, 2, h);
}
function show(force = false) {
  if (!M || dirty()) return;
  const frame = Math.min(
    M.frames - 1,
    Math.floor(audio.currentTime * 30 + 0.0001),
  );
  if (force || shown !== frame) {
    shown = frame;
    const r = renderAt(frame);
    $("phase").textContent =
      r.beat + " · " + (r.seen.at(-1)?.split(".").at(-1) || "…");
    $("now").textContent =
      time(audio.currentTime) + " / " + time(M.dur) + " · " + frame + " 帧";
    paintTracks(frame * 1600);
    const n = M.beats.findLastIndex((v) => v.start <= Math.round(audio.currentTime*48000));
    if (!repeat && listenUntil === null && n !== ix && !audio.paused) select(n, false);
  }
}
function tick() {
  if (!M || audio.paused) return;
  const beat = M.beats[ix];
  if (listenUntil !== null && audio.currentTime >= listenUntil) {
    const end = listenUntil;
    audio.pause();
    seek(end);
    return;
  }
  if (repeat && audio.currentTime >= beat.end / 48000)
    audio.currentTime = beat.start / 48000;
  show();
  requestAnimationFrame(tick);
}
audio.onended = () => {
  if (repeat) seek(M.beats[ix].start / 48000, true);
};
audio.onplay = () => {
  pausePrevious();
  $("play").textContent = "Ⅱ 暂停";
  tick();
};
audio.onpause = () => {
  listenUntil = null;
  $("play").textContent = "▶ 播放";
  show();
};
audio.onseeked = () => show(true);
function startPlayback(player) {
  player.play().catch(error => {
    // Switching tabs or jumping to the source may pause a pending play request.
    if (error.name !== "AbortError") fail(error);
  });
}
function seek(s, play = false) {
  if (!M || dirty()) return;
  listenUntil = null;
  audio.currentTime = Math.max(0, Math.min(M.dur - 0.01, s));
  show(true);
  if (play) startPlayback(audio);
}
function toggle() {
  if (!M || busy || dirty()) return;
  if ($("movie") && !$("movie").hidden) {
    const v = $("movie");
    if (v.paused) startPlayback(v); else v.pause();
    return;
  }
  if (audio.paused) startPlayback(audio);
  else audio.pause();
}
$("art").onclick = $("play").onclick = toggle;
$("speed").onchange = () => (audio.playbackRate = +$("speed").value);
$("safe").onchange = () => ($("guide").hidden = !$("safe").checked);
track.onclick = (e) => {
  if (M && !dirty()) {
    const s = cl((e.offsetX - 58) / (track.clientWidth - 66)) * M.dur;
    select(
      Math.max(
        0,
        M.beats.findLastIndex((b) => b.start <= s * 48000),
      ),
      false,
    );
    seek(s);
  }
};
function step(i) {
  audio.pause();
  seek((shown + i + 0.01) / 30);
}
$("prev").onclick = () => step(-1);
$("next").onclick = () => step(1);
document.onkeydown = (e) => {
  if (document.querySelector("dialog[open]")) return;
  if (/INPUT|TEXTAREA|SELECT|BUTTON|VIDEO/.test(e.target.tagName) || busy || !$("draftCover").hidden) return;
  if ($("movie") && !$("movie").hidden && e.code !== "Space") return;
  if (["ArrowLeft", "ArrowRight", "Space"].includes(e.code)) {
    e.preventDefault();
    if (e.code === "Space") toggle();
    else step(e.code === "ArrowLeft" ? -1 : 1);
  }
};
function current() {
  return M.subs.concat(M.beats[ix].events).find((e) => e.id === $("cue").value);
}
function select(n, start) {
  ix = n;
  const b = M.beats[ix];
  [...$("list").children].forEach((el, i) =>
    el.setAttribute("aria-pressed", i === ix),
  );
  $("spoken").textContent = b.text.replaceAll("\n", "");
  $("cue").replaceChildren(
    ...M.subs
      .filter((s) => s.beat === b.id)
      .map((s) => new Option("字幕 · " + s.text.replace("|", ""), s.id)),
    ...b.events
      .filter((e) => e.action !== "boundary")
      .map((e) => new Option("动画 · " + e.cue + " / " + e.action, e.id)),
  );
  $("cue").onchange();
  if (!start && !audio.paused) {
    const list = $("list"),
      row = list.children[ix];
    if (
      row.getBoundingClientRect().bottom >
        list.getBoundingClientRect().bottom ||
      row.getBoundingClientRect().top < list.getBoundingClientRect().top
    )
      list.scrollTop +=
        row.getBoundingClientRect().top - list.getBoundingClientRect().top - 8;
  }
  if (start) seek(b.start / 48000, true);
}
$("cue").onchange = () => {
  pausePrevious();
  phraseControls();
  const e = current(),
    fmt = (n) => (n / 48000).toFixed(2) + " s";
  const line = e.line || M.beats[ix].line;
  $("where").textContent = M.beats[ix].id + " · 读原稿第 " + line + " 行";
  $("where").onclick = () => focusLine(line);
  $("detail").textContent =
    (e.action
      ? "稿件第 " + e.line + " 行 · 估算词位 " + fmt(e.anchor)
      : "估算句首 " + fmt(e.base)) +
    " · " +
    (e.action ? "动画" : "字幕") +
    "起点 " +
    fmt(e.at) +
    " · 第 " +
    Math.ceil(e.at / 1600) +
    " 帧";
  $("shift").textContent = (edits[$("cue").value] || 0) + " ms";
};
$("loop").onclick = () => {
  repeat = !repeat;
  $("loop").setAttribute("aria-pressed", repeat);
  if (repeat) seek(M.beats[ix].start / 48000, true);
};
$("jump").onclick = () => {
  const pos = current().at / 48000;
  const beat = M.beats[ix];
  seek(Math.max(pos - 1.2, beat.start / 48000), true);
  listenUntil = Math.min(pos + 1.6, beat.end / 48000 - 1 / 30);
};
function update(value, log = true) {
  const e = current(),
    at = e.base + value * 48,
    b = M.beats[ix],
    j = M.subs.indexOf(e);
  if (
    at < b.start ||
    at >= b.end ||
    (j >= 0 &&
      (at >= b.speechEnd ||
        (j === 0 && at > 48000) ||
        (j > 0 && at <= M.subs[j - 1].at) ||
        at >= e.end))
  )
    return notify("调整超出本镜或相邻字幕范围", true);
  if (e.at === at) return;
  if (log) undo.push([ix, e.id, edits[e.id] || 0]);
  e.at = at;
  for (const {illustration: ref} of M.beats) {
    if (ref?.cue === e.id) ref.marker = (at / 1600 - ref.from) / ref.peaks.length;
  }
  if (j > 0) M.subs[j - 1].end = at;
  if (value) edits[e.id] = value;
  else delete edits[e.id];
  $("cue").onchange();
  audio.pause();
  seek(at / 48000 + 0.06);
  disable();
  notify(changed() ? "预览已更新，保存后可导出。" : "已恢复到保存的时间轴。");
}
$("left").onclick = () => update((edits[current().id] || 0) - 100);
$("right").onclick = () => update((edits[current().id] || 0) + 100);
$("reset").onclick = () => update(0);
$("undo").onclick = () => {
  if (undo.length) {
    let [n, k, v] = undo.pop();
    select(n, false);
    $("cue").value = k;
    update(v, false);
  }
};
function mount(item) {
  clearApplication();
  audio.pause();
  stopIntro();
  $("movie")?.pause();
  $("movie")?.remove();
  draft = null;
  clearTimeout(draftTimer);
  revision++;
  listenUntil = null;
  version = item;
  window.history.replaceState(
    null,
    "",
    item.id ? "/?version=" + encodeURIComponent(item.id) : "/",
  );
  M = item.timeline || null;
  draft = savedDraft();
  edits = { ...M?.offsets };
  undo = [];
  repeat = false;
  shown = -1;
  $("loop").setAttribute("aria-pressed", false);
  for (let k of ["script", "voice", "dictionary", "profile"]) {
    $(k).value = rawText[k] = (k === "voice" && item.profile === "engineer-v1") ? "" : item[k];
  }
  displayVoice();
  $("checklist").textContent = "";
  $("title").textContent = M?.title || "开始一条新短片";
  $("episode").textContent = M ? "ROCm　/　EP. " + M.ep + "　/　" + $("voiceName").textContent : "ROCm　/　SHORTS";
  $("output").replaceChildren();
  if (!M) {
    audio.removeAttribute("src");
    audio.load();
    $("history").value = "";
    paintTracks(0);
    tab("edit");
    disable();
    previewPost().catch(fail);
    return;
  }
  $("list").replaceChildren(
    ...M.beats.map((b, i) => {
      const el = document.createElement("button");
      el.className = "shot";
      for (const [tag, val] of [
        ["small", time(b.start / 48000)],
        ["b", b.title],
        ["span", b.art[0]],
      ]) {
        let node = document.createElement(tag);
        node.textContent = val;
        el.append(node);
      }
      el.onclick = () => select(i, true);
      return el;
    }),
  );
  audio.src = media("master.wav");
  audio.playbackRate = +$("speed").value;
  select(0, false);
  seek(0);
  show(true);
  tab("inspect");
  if (item.qa) {
    const info = $("playerInfo"), video = document.createElement("video");
    video.id = "movie";
    video.playsInline = true;
    video.hidden = true;
    info.textContent =
      "全片解码通过 · " +
      item.qa.frames +
      " 帧 · " +
      item.qa.lufs +
      " LUFS · " +
      item.qa.true_peak +
      " dBTP";
    video.src = media("video.mp4");
    if (item.verticalCover) video.poster = media("cover-9x16.png");
    video.controls = true;
    video.preload = "metadata";
    video.onplay = () => audio.pause();
    document.querySelector(".stage").append(video);
  }
  for (const [file, label] of [
    ["video.mp4", "查看 MP4 ↗"],
    ...(M.post ? [["post.txt", "发布文案"]] : []),
    ...(item.hasReport ? [["review.json","检查报告"]] : []),
    ["cover.png", "封面 · 3:4"],
    ...(item.verticalCover ? [["cover-9x16.png", "封面 · 9:16"]] : []),
    ["captions.srt", "字幕"],
    ["master.wav", "混音 WAV"],
    ["episode.md", "分镜原稿"],
    ["timeline.json", "声音时间轴"],
  ]) {
    if (!item.qa && /mp4|zip/.test(file)) continue;
    const a = document.createElement("a");
    a.href = media(file);
    a.className = "link";
    a.target = "_blank";
    a.textContent = label;
    if (!file.endsWith("mp4")) a.download = "EP" + M.ep + "-" + file;
    $("output").append(a);
  }
  disable();
}
async function refresh(id) {
  const data = await api("/state");
  if (!data.history.some((r) => r.id === id)) id = null;
  $("history").replaceChildren(
    new Option("已保存版本", ""),
    ...data.history.map(
      (r) =>
        new Option(
          (r.exported ? "✓ " : "") + "EP" + r.ep + " · " + r.id.slice(9, 15).match(/../g).join(":") + " · " + r.title,
          r.id,
        ),
    ),
  );
  if (id && data.current.id !== id) data.current = await api("/version/" + id);
  $("history").value = data.current.id;
  mount(data.current);
}
function confirmLoss() {
  return (
    !(dirty() || changed()) || confirm("切换后将放弃未保存的修改。继续吗？")
  );
}
$("history").onchange = async () => {
  let id = $("history").value;
  if (!id || !confirmLoss()) {
    $("history").value = version.id;
    return;
  }
  mount(await api("/version/" + id));
  notify("");
};
for (const k of ["edit", "inspect"]) $(k).onclick = () => tab(k);
$("release").onclick = async () => {
  notify("");
  if (!M || dirty()) await previewPost(true).catch(fail);
  else tab("release");
};
for (const id of ["compact", "vertical"]) $(id).onclick = () => {
  compactCover = id === "compact";
  screenMode();
};
$("record").onclick = () => run("preview");
$("revise").onclick = revise;
$("editCover").onclick = editCover;
$("opening").onclick = playIntro;
$("copyTitle").onclick = () => copyText("headline", "标题");
$("copyBody").onclick = () => copyText("postText", "正文");
async function example(name) {
  if (!name || !confirmLoss()) return;
  const response = await fetch("/ui/" + name + ".md");
  if (!response.ok) throw Error("示例暂时无法读取，请检查本地服务。");
  const script = await response.text();
  mount({ ...values(), script, id: "", profile: "engineer-v1", voice: $("profile").options[0].text });
  notify("在「成片与文案」先看发布草稿。检查分镜和读音后，再生成预览。");
}
$("new").onclick = () => example("template");
$("samples").onchange = () => {
  const name = $("samples").value;
  $("samples").value = "";
  example(name);
};
for (let [btn, key] of [
  ["import", "script"],
  ["inVoice", "voice"],
  ["inDict", "dictionary"],
]) {
  $(btn).onchange = async () => {
    const f = $(btn).files[0];
    if (!f) return;
    $(key).value = rawText[key] = new TextDecoder("utf-8", {
      fatal: true,
      ignoreBOM: true,
    }).decode(await f.arrayBuffer());
    $(btn).value = "";
    if (key === "script") {
      draft = null;
      $("draftAdvice").textContent = "";
    }
    $(key).oninput();
  };
  $(key).oninput = () => {
    audio.pause();
    if (key === "script") {
      clearApplication();
      $("title").textContent = $("script").value.split("\n",1)[0].replace(/^\uFEFF?#\s+EP\d+[：:]\s*/, "") || "开始一条新短片";
      $("episode").textContent = "ROCm　/　编辑中";
      notify("");
    }
    queueDraft();
    if (M && !dirty()) show(true);
    disable();
    paintTracks(0);
    $("checklist").textContent = "";
  };
}
$("insert").onclick = () => {
  const el = $("script");
  el.setRangeText(
    $("example").value,
    el.selectionStart,
    el.selectionEnd,
    "end",
  );
  el.focus();
  el.oninput();
};
$("download").onclick = () => {
  const a = document.createElement("a");
  a.download = "episode.md";
  a.href = URL.createObjectURL(new Blob([$("script").value]));
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 5000);
};
$("check").onclick = async () => {
  $("checklist").textContent = "";
  notify("");
  let r;
  try {
    r = await api("/check", values());
    if (!M || dirty()) await previewPost();
  } catch (error) {
    fail(error);
    return;
  }
  $("checklist").textContent = "结构通过 · " + r.beats.length + " 镜 · 点击跳到原稿";
  for (const b of r.beats) {
    const row = document.createElement("button");
    row.textContent = b.id + "　" + b.art[0] + "　" + b.title +
      (b.hits.length ? "　朗读 " + b.hits.map(h => h[1] + " → " + h[2]).join("、") : "");
    row.onclick = () => focusLine(b.line);
    $("checklist").append(row);
  }
};
async function follow(mode) {
  let s;
  do {
    s = await api("/status");
    notify(
      s.message +
        (s.busy
          ? " · " + Math.max(0, Math.round(Date.now() / 1000 - s.start)) + " 秒"
          : ""),
    );
    if (s.busy) await new Promise((res) => setTimeout(res, 800));
  } while (s.busy);
  if (s.error) throw Error(s.error);
  if (s.id) {
    const focus = ["timing","repair","line"].includes(mode) && M
      ? {beat: M.beats[ix].id, cue: $("cue").value} : null;
    await refresh(s.id);
    if (focus && M) {
      const n = M.beats.findIndex(b => b.id === focus.beat);
      if (n >= 0) {
        select(n, false);
        if ([...$("cue").options].some(option => option.value === focus.cue)) {
          $("cue").value = focus.cue;
          $("cue").onchange();
        }
        seek(Math.max(current().at / 48000 - 1.2, M.beats[n].start / 48000));
        $("list").children[n].scrollIntoView({block:"nearest"});
      }
    }
    if (mode === "compact") {
      tab("release");
      notify("小体积版已就绪。请回看字幕和运动画面，原片与素材包已保留。");
    }
    else if (mode === "export") {
      tab("release");
      notify(version.qa.reusedVideo ? "原片校验通过，已沿用视频并更新素材包。" : "成片已导出，请回看开场。");
    }
    else if (M) {
      if (focus) {
        notify(mode === "line" ? "只重录了这一段。点「听这段」对照「听上一版」，再连听前后。" : "新版已保存，已回到刚才的分镜。点「听前后」复查。");
        return;
      }
      const n = M.takes.filter((t) => !t.reused).length;
      notify(
        (n ? "新录 " + n + " 段" : "沿用已有录音") +
          " · " +
          M.beats.length +
          " 镜已对齐，请听审关键术语与数字",
      );
    }
  }
}
async function run(mode) {
  if (busy) return;
  if (mode === "all" && !confirm("重新录制全片，会生成独立版本。继续吗？"))
    return;
  if (
    changed() &&
    mode !== "timing" &&
    !confirm("尚未保存对齐修改，继续将放弃这些调整。")
  )
    return;
  busy = true;
  stopIntro();
  $("movie")?.pause();
  pausePrevious();
  audio.pause();
  disable();
  notify("请求已提交…");
  try {
    await api("/run", {
      ...values(),
      mode,
      beat: mode === "line" ? current().id : M?.beats[ix]?.id || "",
      offsets: edits,
    });
    await follow(mode);
  } finally {
    busy = false;
    disable();
  }
}
for (let [id, mode] of Object.entries({
  build: "preview",
  render: "export",
  compress: "compact",
  repair: "repair",
  retake: "line",
  save: "timing",
  all: "all",
}))
  $(id).onclick = () => run(mode);
window.onbeforeunload = (e) => {
  if (dirty() || changed()) {
    e.preventDefault();
    e.returnValue = "";
  }
};
window.onresize = () => paintTracks(shown * 1600);
// Audition actual phrase boundaries. Subtitle timing can be nudged independently.
const previousAudio = new Audio();
let previousStop = 0;
function pausePrevious() {
  previousAudio.pause();
  $("listenOld").textContent = "听上一版";
}
function trackPrevious() {
  if (previousAudio.paused) return;
  if (previousAudio.currentTime >= previousStop) pausePrevious();
  else requestAnimationFrame(trackPrevious);
}
previousAudio.onplay = trackPrevious;
previousAudio.onended = pausePrevious;
previousAudio.onerror = () => notify("上一版录音暂时不可用，请检查本地文件。", true);

function phraseWindow(timeline, id, padding = 0) {
  const sub = timeline.subs.find(s => s.id === id);
  const beat = timeline.beats.find(b => b.id === sub.beat);
  const index = +id.split(".L")[1] - 1;
  const at = j => (beat.start + (beat.cuts[j] - beat.cuts[0]) * 2) / 48000;
  return [Math.max(0, at(index) - padding), Math.min(timeline.dur, at(index+1) + padding)];
}

function phraseControls() {
  const line = current();
  const visible = line && !line.action;
  $("phrases").hidden = !visible;
  if (!visible) return;
  const index = +line.id.split(".L")[1] - 1;
  $("phraseText").textContent = "第 " + (index+1) + " 段　" + M.beats[ix].text.split("\n")[index];
  const compare = M.retake === line.id && M.parent;
  $("listenOld").hidden = $("returnOld").hidden = !compare;
  $("lineHelp").textContent = compare ?
    "已保存独立版本。听听新旧语气和前后接缝，再决定用哪版。" :
    "每行旁白为一段。重录另存新版，本镜对齐按新录音重算。";
}

function playPhrase(padding) {
  pausePrevious();
  const [start, stop] = phraseWindow(M, current().id, padding);
  repeat = false;
  $("loop").setAttribute("aria-pressed",false);
  seek(start,true);
  listenUntil = stop;
}
$("listenLine").onclick = () => playPhrase(0);
$("listenJoin").onclick = () => playPhrase(0.65);
$("listenOld").onclick = async () => {
  if (!previousAudio.paused) return pausePrevious();
  audio.pause();
  const item = M, id = current().id;
  const parent = await api("/version/" + M.parent);
  if (busy || M !== item || current()?.id !== id || $("inspectbox").hidden) return;
  const [start, stop] = phraseWindow(parent.timeline, id);
  previousAudio.src = "/media/" + parent.id + "/master.wav";
  previousAudio.currentTime = start;
  previousAudio.playbackRate = +$("speed").value;
  previousStop = stop;
  $("listenOld").textContent = "暂停旧版";
  startPlayback(previousAudio);
};
$("returnOld").onclick = async () => {
  if (!confirmLoss()) return;
  const id = current().id, n = ix;
  const before = M, parent = await api("/version/" + M.parent);
  if (before !== M || busy) return;
  $("history").value = parent.id;
  mount(parent);
  select(n,false);
  $("cue").value = id;
  $("cue").onchange();
  seek(phraseWindow(M,id)[0]);
  notify("已切回上一版。重录版本仍可从历史记录打开。");
};

async function init() {
  await refresh(new URLSearchParams(location.search).get("version"));
  if ((await api("/status")).busy) {
    busy = true;
    disable();
    try {
      await follow();
    } finally {
      busy = false;
      disable();
    }
  }
}
