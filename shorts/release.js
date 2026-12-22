// Presentation only. Claims, numbers and the exported text come from the same board.
let draft = null;
let compactCover = false, draftTimer, revision = 0;
function savedDraft() {
  if (!M?.post || !version.verticalCover || !M.beats[0].poster) return null;
  return { ...M, feed: media("cover.png"), vertical: media("cover-9x16.png") };
}

function queueDraft() {
  clearTimeout(draftTimer);
  revision++;
  if (M && !dirty()) {
    draft = savedDraft();
    $("title").textContent = M.title;
    $("episode").textContent = "ROCm　/　EP. " + M.ep + "　/　" + $("voiceName").textContent;
    return;
  }
  if (draft) $("draftAdvice").textContent = "正在更新预览…";
  draftTimer = setTimeout(() => {
    if (!busy && !$("editbox").hidden) previewPost().catch(draftIssue);
  }, 330);
}

let stopAfterIntro = null;

// The static poster has no timeline. Draw it with the same canvas functions as
// export, then restore the live player even if the layout fails.
function sketch(board) {
  const active = M, clock = t, errors = err;
  try {
    M = {ep: board.ep, dur: Infinity, beats: board.beats};
    err = [];
    t = 0;
    const draw = (height) => {
      cv.height = height;
      c.lineCap = c.lineJoin = "round";
      paper();
      graphCover(board.beats[0].poster, 0);
      return cv.toDataURL();
    };
    const vertical = draw(1920);
    t = 20 / 30;
    const feed = draw(1440);
    if (err.length) throw Error("封面文字过长，请精简后再试。");
    return {feed, vertical};
  } finally {
    M = active;
    t = clock;
    err = errors;
    cv.height = 1920;
    if (M) renderAt(Math.max(0, shown));
  }
}

async function previewPost(open = false) {
  const script = value("script"), item = version;
  clearTimeout(draftTimer);
  const seq = ++revision;
  let board;
  try {
    board = await api("/outline", {script});
  } catch (e) {
    if (seq !== revision || item !== version || busy) return;
    throw e;
  }
  if (seq !== revision || item !== version || script !== value("script") || busy) return;
  const poster = board.beats[0].poster;
  // Changing a caption or paragraph should not redraw two full-size covers.
  const same = draft?.vertical && board.ep === draft.ep && board.beats[0].layout === draft.beats[0].layout &&
    JSON.stringify(poster) === JSON.stringify(draft.beats[0].poster);
  const covers = same ? {feed: draft.feed, vertical: draft.vertical} : poster ? sketch(board) : {};
  draft = {...board, ...covers};
  $("title").textContent = board.title;
  $("draftAdvice").textContent = board.post.notes.join(" ");
  $("episode").textContent = "ROCm　/　EP. " + board.ep + "　/　" + $("voiceName").textContent;
  if (open) tab("release");
  else screenMode();
}

function draftIssue(error) {
  if (draft) $("draftAdvice").textContent = "保留上次预览 · " + error.message;
  else $("empty").textContent = error.message;
}

function screenMode() {
  const editing = !$("editbox").hidden;
  const staticOnly = !M || dirty() || (editing && !!draft);
  if (editing && draft) {
    const title = draft.post.title;
    $("draftCount").textContent = "发布标题  ·  " + Array.from(title).length + " 字";
    $("draftHeadline").textContent = title;
    if (M && !dirty()) $("draftAdvice").textContent = draft.post.notes.join(" ");
  }
  const release = !$("releasebox").hidden;
  const movie = !staticOnly && release && !!version.qa;
  const video = $("movie");
  if (video) {
    video.hidden = !movie;
    if (!movie) video.pause();
  }
  const small = staticOnly && !release && compactCover && !!draft?.feed;
  $("ratios").hidden = !staticOnly || release || !draft?.feed;
  $("compact").setAttribute("aria-pressed", small);
  $("vertical").setAttribute("aria-pressed", !small);
  $("draftSummary").hidden = !staticOnly || release || !draft;
  document.querySelector(".stage").classList.toggle("feedAspect", small);
  $("screenLabel").textContent = small ? "3:4　信息流封面" : movie ? "9:16　成片回看" :
    staticOnly ? "9:16　封面预览" : "9:16　实时预览";
  $("art").hidden = movie || staticOnly;
  $("draftCover").hidden = !staticOnly || !draft?.vertical;
  if (staticOnly && draft?.vertical) {
    $("draftCover").alt = small ? "3:4 信息流封面" : "9:16 封面预览";
    const src = small ? draft.feed : draft.vertical;
    if ($("draftCover").getAttribute("src") !== src) $("draftCover").src = src;
  }
  $("empty").hidden = !staticOnly || !!draft?.vertical;
  $("empty").textContent = draft ? "生成预览后查看首镜" : "正在读取分镜…";
  $("opening").hidden = !release || staticOnly;
  $("playerInfo").hidden = !movie;
  for (const id of ["transport", "position", "safety", "timeline"])
    $(id).hidden = movie || staticOnly;
  $("guide").hidden = movie || staticOnly || !$("safe").checked;
}

function presentDelivery(info) {
  $("delivery").hidden = !info;
  if (!info) return;
  const mb = n => (n / 1e6).toFixed(2) + " MB";
  const original = info.file === "video.mp4";
  const download = $("compactDownload"), preview = $("compactPreview");
  $("compress").hidden = !!info.file;
  download.hidden = !info.file;
  preview.hidden = !info.file || original;
  const size = mb(info.originalBytes);
  if (!info.file) {
    $("sizeLabel").textContent = "原片 " + size + " · 分享目标 ≤ " + info.limitMB + " MB";
    $("sizeTip").textContent = "保留 1080p 和原声。另存副本，完成后检查画质。";
    return;
  }
  $("sizeLabel").textContent = original
    ? "原片 " + size + " · 无需压缩"
    : "分享版 " + mb(info.bytes) + " · 原片 " + size;
  $("sizeTip").textContent = "邮件附件编码后约 " + mb(info.mimeBytes) + "，另计正文和签名。";
  preview.href = download.href = media(info.file);
  download.download = "EP" + M.ep + "-" + info.file;
  download.textContent = original ? "下载原片 ↓" : "下载小体积版 ↓";
}

function presentPost() {
  const saved = M && !dirty(), ready = saved && version.qa;
  const board = saved ? M : draft;
  const post = board.post;
  $("editCover").hidden = !board.beats[0].poster;
  $("output").hidden = !saved;
  $("render").hidden = !saved || !!ready;
  $("record").hidden = !!saved;
  $("kit").hidden = !ready;
  presentDelivery(ready && version.delivery);
  if (ready) {
    $("kit").href = media("kit.zip");
    $("kit").download = "EP" + M.ep + "-kit.zip";
  }
  $("copied").textContent = "";
  $("feed").hidden = !saved && !draft.feed;
  if (!$("feed").hidden) $("feed").src = saved ? media("cover.png") : draft.feed;
  $("review").textContent = !saved ? "封面草稿 · 还没录音。生成预览后，听一听第一句话。" :
    !post ? "旧版没有随片文案。可在分镜末尾添加文案，再生成新版。" :
    "请用手机复看开场、数字和字幕。文件保存在本机，发布由你决定。";
  $("counter").textContent = post ? "发布标题　/　" + Array.from(post.title).length + " 字" : "原片标题";
  $("headline").textContent = post?.title || board.title;
  $("copyBody").hidden = $("postText").hidden = !post;
  $("postText").replaceChildren();
  for (const text of post?.body.split("\n\n") || []) {
    const para = document.createElement("p");
    para.textContent = text;
    if (text.startsWith("#") || text.includes("https://github.com/"))
      para.className = "accent";
    $("postText").append(para);
  }
  $("copyNotes").textContent = post?.notes.join(" ") || "";
  $("copyNotes").hidden = !$("copyNotes").textContent;
}

async function copyText(id, label) {
  const el = $(id);
  try {
    const text = id === "postText" ? [...el.children].map(p => p.textContent).join("\n\n") : el.textContent;
    await navigator.clipboard.writeText(text);
    $("copied").textContent = label + "已复制";
  } catch {
    window.getSelection().selectAllChildren(el);
    $("copied").textContent = "已选中，请按 Ctrl+C";
  }
}

function stopIntro() {
  if (stopAfterIntro !== null) cancelAnimationFrame(stopAfterIntro);
  stopAfterIntro = null;
}

function playIntro() {
  stopIntro();
  const player = version.qa ? $("movie") : audio;
  if (player === audio) {
    repeat = false;
    $("loop").setAttribute("aria-pressed", "false");
    select(0, false);
  }
  player.currentTime = 0;
  startPlayback(player);
  function watch() {
    if (player.paused || player.currentTime >= 5) {
      player.pause();
      stopAfterIntro = null;
    } else stopAfterIntro = requestAnimationFrame(watch);
  }
  stopAfterIntro = requestAnimationFrame(watch);
}

function editCover() {
  tab("edit");
  const el = $("script");
  const match = /####\s+封面\s*\n[ \t]*([^\n]+)/.exec(el.value);
  if (match) focusLine(el.value.slice(0, match.index).split("\n").length + 1);
}

function revise() {
  tab("edit");
  const el = $("script");
  let pos = el.value.search(/^##[ \t]+发布文案[ \t]*$/m);
  if (pos < 0) {
    pos = el.value.length + 2;
    el.value += "\n\n## 发布文案\n标题 | {片名}\n";
    el.oninput();
    notify("在标题下方，每段写一行「正文 | 内容」。检查分镜即可预览。");
  }
  el.focus();
  el.setSelectionRange(pos, pos);
  el.scrollTop = el.scrollHeight;
}
