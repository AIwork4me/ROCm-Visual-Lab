// Presentation only. Claims, numbers and the exported text come from the same board.
let draft = null;
let stopAfterIntro = null;

// The static poster has no timeline. Draw it with the same canvas functions as
// export, then restore the live player even if the layout fails.
function sketch(board) {
  const active = M, clock = t, errors = err;
  try {
    M = {ep: board.ep, dur: Infinity};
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
  const board = await api("/outline", {script});
  if (item !== version || script !== value("script") || busy) return;
  const covers = board.beats[0].poster ? sketch(board) : {};
  draft = {...board, ...covers};
  $("title").textContent = board.title;
  $("episode").textContent = "ROCm　/　EP. " + board.ep + "　/　" + $("voiceName").textContent;
  if (open) tab("release");
  else screenMode();
}

function screenMode() {
  const staticOnly = !M || dirty();
  const release = !$("releasebox").hidden;
  const movie = !staticOnly && release && !!version.qa;
  const video = $("movie");
  if (video) {
    video.hidden = !movie;
    if (!movie) video.pause();
  }
  $("screenLabel").textContent = movie ? "9:16　成片回看" :
    staticOnly ? "9:16　封面预览" : "9:16　实时预览";
  $("art").hidden = movie || staticOnly;
  $("draftCover").hidden = !staticOnly || !draft?.vertical;
  if (staticOnly && draft?.vertical) $("draftCover").src = draft.vertical;
  $("empty").hidden = !staticOnly || !!draft?.vertical;
  $("empty").textContent = draft ? "生成预览后查看首镜" : "检查分镜，预览封面";
  $("opening").hidden = !release || staticOnly;
  $("playerInfo").hidden = !movie;
  for (const id of ["transport", "position", "safety", "timeline"])
    $(id).hidden = movie || staticOnly;
  $("guide").hidden = movie || staticOnly || !$("safe").checked;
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
  player.play().catch(fail);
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
  if (match) {
    el.focus();
    el.scrollTop = 0;
    el.setSelectionRange(match.index + match[0].length - match[1].length, match.index + match[0].length);
    // Center the selected line, retaining the original Markdown verbatim.
    const lines = el.value.slice(0, el.selectionStart).split("\n").length;
    el.scrollTop = lines * parseFloat(getComputedStyle(el).lineHeight) - el.clientHeight / 2;
  }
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
