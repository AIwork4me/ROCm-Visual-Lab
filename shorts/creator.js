// Local authoring helpers. Deliberate application is the only write to Markdown.
const scriptBox = $("script");
let undoApplication = null;
function clearApplication() {
  undoApplication = null;
  $("restoreDraft").hidden = true;
}
function showDialog(id) {
  audio.pause();
  pausePrevious();
  $("movie")?.pause();
  $(id).showModal();
}
for (const btn of document.querySelectorAll("[data-close]"))
  btn.onclick = () => btn.closest("dialog").close();

async function applyText(text, line, dialog, message) {
  const before = scriptBox.value, item = version;
  await api("/outline", {script:text});
  if (busy || version !== item || before !== scriptBox.value)
    throw Error("原稿已经变化，请重新打开。");
  if (changed() && !confirm("应用后会放弃未保存的时间微调。继续吗？")) return;
  if (changed()) mount(version);
  $(dialog).close();
  tab("edit");
  scriptBox.value = text;
  scriptBox.oninput();
  if (text !== before) {
    undoApplication = before;
    $("restoreDraft").hidden = false;
  }
  focusLine(line);
  notify(message);
}
$("restoreDraft").onclick = () => {
  if (undoApplication === null) return;
  scriptBox.value = undoApplication;
  scriptBox.oninput();
  scriptBox.focus();
};

const newStory = () => $("placement").value === "new";
let proposalSeq = 0;
function resetProposal() {
  proposalSeq++;
  $("proposal").hidden = true;
  $("assistError").textContent = "";
  $("projectName").hidden = !newStory();
  $("useProposal").textContent = newStory() ? "检查并替换草稿" : "检查并追加";
}
$("assist").onclick = () => {
  $("placement").value = scriptBox.value.trim() ? "append" : "new";
  resetProposal();
  showDialog("composer");
  $("words").focus();
};
for (const id of ["words","projectName","placement"]) $(id).oninput = resetProposal;
$("tryWords").onclick = () => {
  $("words").value = "先导入分镜，再生成预览，最后导出短片。\n\n封面决定第一眼，标题告诉你看什么。";
  if (!$("projectName").value) $("projectName").value = "短片怎么做？";
  resetProposal();
};
$("propose").onclick = async () => {
  resetProposal();
  const seq = proposalSeq;
  try {
    const data = await api("/suggest", {script:scriptBox.value,text:$("words").value,
      new:newStory(), title:$("projectName").value});
    if (seq !== proposalSeq) return;
    $("generated").value = data.md;
    $("proposalHints").textContent = data.hints.join("　·　");
    $("proposal").hidden = false;
    $("useProposal").scrollIntoView({block:"nearest"});
  } catch(e) {
    if (seq === proposalSeq) $("assistError").textContent = e.message;
  }
};
$("useProposal").onclick = async () => {
  const source = scriptBox.value;
  let md = $("generated").value.trim(), n = 1;
  if (!newStory()) {
    const footer = source.search(/^##[ \t]+发布文案[ \t]*$/m);
    const before = (footer < 0 ? source : source.slice(0,footer)).trimEnd();
    n = before.split("\n").length+2;
    md = before+"\n\n"+md+"\n\n"+(footer<0?"":source.slice(footer));
  }
  try {
    await applyText(md,n,"composer","分镜已检查。可以继续改稿，尚未录音。");
  } catch(e) {
    $("assistError").textContent = "合并后的分镜 · "+e.message;
  }
};

const titleRow = /^标题[ \t]*\|[ \t]*(.+)$/m;
const footerRow = /^##[ \t]+发布文案[ \t]*$/m;
const posterRow = /^####[ \t]+封面[ \t]*\n(?:[ \t]*\n)*[^\n]+/m;
let coverPlans = [], selectedPlan = 0;
function coverScript(layout, pattern) {
  let src = scriptBox.value;
  if (!pattern.trim()) throw Error("请填写发布标题。");
  if (!posterRow.test(src)) throw Error("请先在第一镜填写封面。");
  const styleRow = /^####[ \t]+版式[ \t]*\n(?:[ \t]*\n)*[^\n]+\n?/m;
  if (styleRow.test(src)) src = src.replace(styleRow,"");
  if (layout !== "经典黄") src = src.replace(posterRow, row=>row+"\n#### 版式\n"+layout);
  const title = "标题 | "+pattern.trim();
  if (titleRow.test(src)) return src.replace(titleRow,()=>title);
  if (footerRow.test(src)) return src.replace(footerRow,row=>row+"\n"+title);
  return src.trimEnd()+"\n\n## 发布文案\n"+title+"\n";
}

async function boardFor(script) {
  const board = await api("/outline",{script});
  if (!board.beats[0].poster) throw Error("请先在首镜添加六项封面文案。");
  return {...board,...sketch(board)};
}
function selectPlan(i) {
  selectedPlan = i;
  $("titlePattern").value = coverPlans[i].pattern;
  [...$("choices").children].forEach((node,j)=>node.setAttribute("aria-pressed",j===i));
  $("coverError").textContent = "";
  $("titlePattern").oninput();
}
async function chooseCover() {
  try {
    const source = scriptBox.value;
    const board = await api("/outline",{script:source});
    if (!board.beats[0].poster) throw Error("请先在首镜添加六项封面文案。");
    const layout = board.beats[0].layout || "经典黄";
    const original = source.match(titleRow)?.[1] || "{片名}";
    const patterns = [original,"{主题}{收益}｜{结果}","{结果}，{提问}"];
    if (original === patterns[1]) patterns[1] = "{结果}｜{片名}";
    if (original === patterns[2]) patterns[2] = "{主题}，{结果}";
    const styles = [layout,...["经典黄","薄荷蓝","珊瑚红"].filter(l=>l!==layout)];
    const plans = await Promise.all(styles.map(async (style,i)=>{
      const pattern = patterns[i];
      const candidate = await boardFor(coverScript(style,pattern));
      return {style,pattern,candidate};
    }));
    if (source !== scriptBox.value || busy) return;
    coverPlans = plans;
    $("choices").replaceChildren(...plans.map(({style,candidate},i)=>{
      const btn = document.createElement("button");
      const img = document.createElement("img");
      img.alt = style+" 3:4 封面";
      img.src = candidate.feed;
      const name = document.createElement("small");
      name.textContent = style + (i ? "" : " · 当前");
      const title = document.createElement("strong");
      title.textContent = candidate.post.title;
      btn.append(img,name,title);
      btn.onclick = () => selectPlan(i);
      return btn;
    }));
    selectPlan(0);
    showDialog("covers");
  } catch(e) {fail(e);}
}
$("pick").onclick = $("choose").onclick = chooseCover;
let titleTimer;
$("titlePattern").oninput = () => {
  const plan = coverPlans[selectedPlan], pattern = $("titlePattern").value;
  plan.pattern = pattern;
  $("coverError").textContent = "";
  clearTimeout(titleTimer);
  titleTimer = setTimeout(async () => {
    const valid = () => $("covers").open && plan === coverPlans[selectedPlan] && pattern === plan.pattern;
    if (!valid()) return;
    try {
      const board = await api("/outline",{script:coverScript(plan.style,pattern)});
      if (!valid()) return;
      $("choices").children[selectedPlan].querySelector("strong").textContent = board.post.title;
      $("coverError").textContent = board.post.notes.join(" ");
    } catch(e) {
      if (valid()) $("coverError").textContent = e.message;
    }
  },220);
};
async function processCover(apply) {
  const {style,pattern} = coverPlans[selectedPlan];
  try {
    const script = coverScript(style,pattern);
    const candidate = await boardFor(script);
    if (!$("covers").open || pattern !== $("titlePattern").value || style !== coverPlans[selectedPlan].style) return;
    if (apply) {
      const line = script.slice(0,script.search(posterRow)).split("\n").length+1;
      await applyText(script,line,"covers","封面与发布标题已写入原稿。生成预览后再导出，旁白没变时沿用录音。");
    } else showFeed(candidate,false);
  } catch(e) { $("coverError").textContent = e.message; }
}
$("useCover").onclick = () => processCover(true);
$("candidateFeed").onclick = () => processCover(false);

function returnToFeed() {
  $("phoneMovie").pause();
  $("immersive").hidden = true;
  $("browse").hidden = false;
}
function showFeed(board, hasMovie) {
  returnToFeed();
  $("feedImage").src = board.feed;
  $("feedTitle").textContent = $("phoneCaption").textContent = board.post.title;
  $("phoneVertical").src = board.vertical;
  $("phoneVertical").hidden = hasMovie;
  $("phoneMovie").hidden = !hasMovie;
  if (hasMovie) {
    $("phoneMovie").src = media("video.mp4");
    $("phoneMovie").poster = board.vertical;
  }
  $("mobileNote").textContent = "点左上角的笔记查看" + (hasMovie ? "有声成片" : "竖版封面，导出后可播放成片") +
    "。周围是示意内容，实际裁切和控件以手机端为准。";
  showDialog("mobile");
}
$("openTile").onclick = () => {
  $("immersive").hidden=false;
  $("browse").hidden=true;
  if (!$("phoneMovie").hidden) {
    $("phoneMovie").currentTime = 0;
    startPlayback($("phoneMovie"));
  }
};
$("toFeed").onclick = returnToFeed;
$("mobile").onclose = () => {
  returnToFeed();
  $("phoneMovie").removeAttribute("src");
  $("phoneMovie").load();
};
$("simulate").onclick = $("feedView").onclick = async () => {
  try {
    const script = scriptBox.value;
    const saved = M && !dirty() && savedDraft();
    const board = saved || await boardFor(script);
    if (scriptBox.value === script && !busy) showFeed(board,!!saved && !!version.qa);
  } catch(e) {fail(e);}
};

let auditSequence = 0;
async function showAudit(expand=false) {
  const panel = $("reviewPanel");
  const seq = ++auditSequence, script = value("script"), item = version;
  const active = () => seq === auditSequence && script === value("script") &&
    item === version && !$("releasebox").hidden;
  panel.hidden = false;
  panel.textContent = "正在核对当前版本…";
  let result;
  try {
    result = await api("/preflight",{...values(),previous:M && !dirty() ? version.id : ""});
  } catch(e) {
    if (active()) panel.textContent = e.message;
    return;
  }
  if (!active()) return;
  panel.replaceChildren();
  const count = result.checks.reduce((n,row)=>n+row.issues.length,0);
  const pending = result.checks.filter(row=>row.state==="pending").length;
  const box = document.createElement("details");
  box.open = expand || count>0;
  const headline = document.createElement("summary");
  const checked = result.checks.filter(row=>row.state==="ok").length;
  headline.textContent = "发布前检查　" + checked+" 项未发现异常" +
    (count ? " · "+count+" 处请复核" : "") + (pending ? " · "+pending+" 项待测" : "")+"　/　待人审";
  box.append(headline);
  for (const row of result.checks) {
    const block = document.createElement("div");
    block.className = "auditRow "+row.state;
    const title = document.createElement("b"), text=document.createElement("small");
    title.textContent = ({ok:"✓ ",pending:"○ ",review:"! "})[row.state]+row.label;
    text.textContent = row.summary;
    block.append(title,text);
    for (const issue of row.issues) {
      const timed = issue.cue && M && !dirty();
      const jump = timed || issue.line;
      const node = document.createElement(jump ? "button" : "p");
      node.textContent = issue.text + (jump ? timed ? "　查看画面 ›" : "　查看原文 ›" : "");
      if (timed) node.onclick = () => {
        const sub = M.subs.find(s=>s.id===issue.cue);
        tab("inspect");
        select(M.beats.findIndex(b=>b.id===sub.beat),false);
        $("cue").value=sub.id;
        $("cue").onchange();
        $("safe").checked=true;
        $("safe").onchange();
        seek(issue.frame != null ? issue.frame/30 : sub.at/48000);
      };
      else if (issue.line) node.onclick=()=>focusLine(issue.line);
      block.append(node);
    }
    box.append(block);
  }
  const end = document.createElement("small");
  end.textContent=result.manual;
  box.append(end);
  if (pending && M && !dirty()) {
    const btn = document.createElement("button");
    btn.textContent = "生成新版预览并检查";
    btn.onclick = ()=>run("preview");
    box.append(btn);
  }
  panel.append(box);
}
$("audit").onclick = () => showAudit(true);
init();
