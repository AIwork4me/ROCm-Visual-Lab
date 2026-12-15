// Portrait close-ups of the actual controls. All movement is a function of
// the current frame, including the cue in the recorded example waveform.
function clickAt(x, y, v, scale = 1) {
  const p = inout(v);
  group(x + 80 * (1 - p), y + 55 * (1 - p), scale * (1 - 0.24 * sin(pi * p)), -0.13, () => {
    if (v > 0 && v < 1) {
      fade(sin(pi * v), () => disc(0, 0, 16 + 50 * v, null, R, 8));
    }
    path("M0 0 L7 79 L26 60 L43 93 L61 83 L43 50 L73 47Z", W, N, 7);
  });
}

function assetIcon(x, y, kind, scale = 1) {
  group(x, y, scale, 0, () => {
    if (kind === 0) {
      card(-71,-85,142,170,16,W,6);
      box(-50,-61,100,76,9,T,N,6);
      disc(27,-39,12,Y,N,4);
      path("M-46 10 L-15 -30 L19 10Z", W,N,5);
      line(-41,37,39,37,N,9);
      line(-41,57,8,57,N,9);
    } else if (kind === 1) {
      card(-66,-97,132,194,24,R,6);
      line(-20,-75,20,-75,N,9);
      disc(0,0,45,W,N,6);
      path("M-10 -19 L20 0 L-10 19Z",N,N,4);
      line(-31,75,31,75,W,7);
    } else {
      path("M-70 -87 H25 L69 -43 V88 H-70Z",W,N,7);
      path("M25 -87 V-43 H69Z",Y,N,6);
      line(-42,-29,0,-29,N,8);
      for (const j of [0,1,2]) line(-42,j*26,j===2?1:42,j*26,N,8);
      group(53,29,0.75,0.54,()=>{
        box(-16,-80,32,130,6,Y,N,7);
        path("M-16 50 H16 L0 89Z",W,N,6);
        box(-16,-96,32,26,6,R,N,6);
      });
    }
  });
}

function unpack(b, dt, show, finish, phase) {
  const [,name,video] = b.art;
  const intro = inout((phase - 0.58) / 0.42);
  fade(intro, () => {
    for (let i = 0; i < 3; ++i) {
      const age = dt - (b.events.find(e=>e.action === "reveal")?.at ?? 0) / 48000;
      const active = i ? cl((age - (i === 1 ? 1.15 : 2.35)) / 0.46) : show;
      const x = 246 + 264*i;
      group(x, 719 + 12 * sin(3*t + i) - 22*ez(active), .85 + .14*pop(active), 0, () => {
        box(-110,-130,220,256,23,active ? [T,Y,"#a6caff"][i] : D, null);
        assetIcon(0,0,i);
      });
      txt(["封面",video,"文案"][i],x,908,50,active?Y:W,220);
    }
  });
  fade(inout((phase-0.7)/0.30), () => {
    group(337,1163,1+.06*pop(finish),-.04,()=>{
      card(-224,-89,448,178,30,finish?Y:W);
      txt(name,0,2,71,N,367);
    });
    if (finish) {
      arrow(338,1045,338,1009,N,15);
      spark(118,1041,.71);
    }
    txt(b.poster?.[5] || "ROCm Visual Lab",o,1360,39,N,838);
  });
}

function windowCard(step, label, color=T) {
  card(100,539,820,741,31,W);
  box(100,539,820,109,[30,30,0,0],N);
  box(132,563,93,60,12,color,null);
  mono(step,178,596,44,N);
  txt(label,254,593,48,W,623,"Microsoft YaHei","left");
}

function buttonAt(x, y, label, w, active, size=46) {
  group(x,y,1-.05*sin(pi*active),0,()=>{
    card(-w/2,-53,w,106,18,active ? T : W,6);
    txt(label,0,0,size,N,w-32);
  });
}

function coverCard(x,y,w,compact,poster,angle,opening=null,progress=0) {
  const height = compact ? 1440 : 1920, scale = w / 1080;
  group(x,y,scale,angle,()=>{
    c.translate(-540,-height/2);
    box(20,20,1080,height,32,N,N,14);
    c.save();
    c.beginPath();
    c.roundRect(0,0,1080,height,30);
    c.clip();
    paper();
    if (opening?.[0] === "开箱") {
      graphCover(poster,progress,true,compact);
      unpack({art:opening,poster,events:[]},progress*3,progress,progress,progress);
    } else graphCover(poster,0,false,compact);
    c.restore();
    box(0,0,1080,height,30,null,N,18);
  });
}

function sampleTrack(ref, shift, filled) {
  const x=152, w=710, y=879;
  box(x-13,y-117,w+26,234,18,N,N);
  if (!ref) return;
  const peaks = ref.peaks;
  const dot = ref.marker + shift;
  for (let i=0; i<118; ++i) {
    const h = Math.max(2,peaks[Math.floor(i*peaks.length/118)] * 81);
    line(x+6*i,y-h,x+6*i,y+h,i/118 < filled ? T : "#94b1c7",3.9);
  }
  const pos = x+w*dot;
  line(pos,743,pos,1017,R,7);
  path("M"+pos+" 764 l-17 -25 h34Z",R,null);
  return pos;
}

function tourShot(b, dt, show, finish) {
  const [kind,a,h] = b.art, g=ez(show), u=ez(finish);
  const data=b.illustration;
  if (kind === "开箱") {
    if (b.poster) graphCover(b.poster,1,true); else timerPanel();
    unpack(b,dt,show,finish,1);
    return true;
  }
  if (!["导入","标记","声轨","微调","双封面","发帖","打包","仓库"].includes(kind)) return false;
  title(b.scene.title,b.title,["标记","微调","发帖"].includes(kind)?T:Y);
  if (kind === "导入") {
    windowCard("01","分镜稿");
    txt("ROCm Visual Lab",151,750,48,N,393,"Bahnschrift","left");
    buttonAt(735,745,a,276,show);
    box(144,859,733,351,18,P,N,5);
    if (show) {
      const words=["# EP"+M.ep+"：这条视频…","## S03：盯住这四个方块","#### 旁白","加起来，正好"+h+"。"];
      const elapsed = dt-(b.events[0].at-b.start)/48000;
      words.forEach((s,i)=>{
        const y=922+i*77;
        if (i===3 && u) box(164,y-31,614*u,63,7,Y,null);
        const l=cl((elapsed-i*.35)/.4);
        mono(s.slice(0,Math.ceil(s.length*l)),179,y,43,i===2?"#107a68":N,668,"left");
      });
    } else {
      mono("episode.md",510,1035,68,"#647587");
    }
    clickAt(811-95*u,776+388*u,finish || show,.93);
    tag(o,1313,"Markdown  /  .md",505,Y,47,-.025);
  }
  if (kind === "标记") {
    const rows = [
      ["旁白","加起来，正好"+a+"。",1],
      ["动画","格子 | FP32 | 4 | 32 比特",show],
      ["事件",a+"  →  "+h,finish]
    ];
    rows.forEach(([key,body,prog],i)=>{
      const y=645+i*226;
      group(o,y+12*(1-ez(prog)),1,0,()=>{
        card(-402,-96,804,191,25,prog?W:"#e7e6dd",7);
        mono("#### "+key,-363,-45,43,prog?"#09695c":"#657488",720,"left");
        if (prog) {
          if(i===0 && u) box(-84,1,201*u,65,7,Y,null);
          if(i===2) box(-369,1,210*u,65,7,Y,null);
          mono(body,-360,39,48,N,724,"left");
        } else line(-355,36,232,36,"#b3bebd",10);
      });
    });
    if (u) {
      line(257,1199,257,1235,N,7);
      line(257,1235,756,1235,N,7);
      line(756,1235,756,1199,N,7);
      tag(o,1308,"画出括号",334,Y,47,-.028);
    }
  }
  if (kind === "声轨" || kind === "微调") {
    const edit=kind==="微调";
    windowCard(edit?"02":"01", edit?"对齐预览":"女工程师 · 像同事聊天");
    const marker=data?.marker ?? .5;
    txt("「"+(edit?"四个字节":h)+"」",o,705,51,N,665);
    const shift=edit ? -(1-u)*3/(data?.peaks.length || 300) : 0;
    const start = Math.max(0, Math.round(marker * data.peaks.length) - 27);
    const detail = data.peaks.slice(start, start+54);
    const snippet = edit ? {peaks: detail, marker: (marker * data.peaks.length-start)/detail.length} : data;
    const offset = shift * data.peaks.length / snippet.peaks.length;
    const pos=sampleTrack(snippet,offset,edit?snippet.marker+offset:mix(0,marker,g));
    if (edit) {
      buttonAt(326,1130,a,309,show);
      buttonAt(691,1130,h,359,finish,43);
      clickAt(404+400*u,1156,finish || show,.93);
      group(pos,1005,.94 + .09*pop(finish),0,()=>tag(0,0,finish?"+100 ms":"0 ms",260,Y,45));
      if (finish) tag(o,1316,"保存为新版",415,T,48,-.018);
    } else {
      buttonAt(o,1132,a,419,show);
      if (!finish) clickAt(644,1165,show,.94);
      else {
        group(pos,1011,.8+.2*pop(finish),0,()=>tag(0,0,h,267,Y,42,-.03));
        tag(o,1311,"停顿  →  估算词位",572,T,47,-.025);
      }
    }
  }
  if (kind === "双封面") {
    const poster=data?.poster;
    if (poster) {
      const scale = .86 + .14*pop(show);
      coverCard(504-232*g,890,466-89*g,true,poster,-.045);
      const click = (b.events.find(e=>e.action==="result")?.at - b.start)/48000;
      const opened = Number.isFinite(click) ? cl((dt - click - .48)/.72) : u;
      if (show) coverCard(728,886,348*scale,false,poster,.037-.037*u,data.opening,opened);
      tag(504-232*g,1241,a,197,Y,54,-.045);
      if (show) tag(731,1241,h,205,T,54,.04);
      if (finish) {
        fade(1-inout(opened),()=>group(724,977,pop(finish),0,()=>{
          disc(0,0,58,Y,N,7);
          path("M-16 -29 L29 0 L-16 29Z",N,N,6);
        }));
        spark(912,638,.81);
      }
    }
  }
  if (kind === "发帖") {
    windowCard("03","成片与文案");
    txt("## 发布文案",160,732,47,N,610,"Consolas","left");
    box(146,802,720,91,14,P,N,4);
    mono("标题 |",178,853,48,N,196,"left");
    box(373,816,204,64,8,T,null);
    mono(a,475,853,47);
    txt("…",626,852,50);
    if (show) {
      arrow(472,905,472,937,N,15);
      const headline = data.headline;
      box(141,955,734*g,84,12,Y,null);
      fade(g,()=>txt(headline,508,997,45,N,698));
    }
    if (finish) {
      const repo=data.repo || h;
      fade(u,()=>{
        mono("github.com/"+repo.split("/")[0]+"/",o,1122,46,N,723);
        mono(repo.split("/")[1]||"",o,1180,53,N,720);
        tag(o,1312,"复制正文",334,T,47,-.026);
      });
    } else {
      txt("封面",331,1136,50);
      arrow(423,1136,586,1136);
      txt("标题",693,1136,50);
    }
  }
  if (kind === "打包") {
    buttonAt(o,626,show?h:a,553,show);
    if (!finish) clickAt(713,650,show,.89);
    group(o,984,1,-.029,()=>{
      path("M-329 191 V-151 Q-329 -175 -306 -175 H-117 L-70 -124 H306 Q331 -124 331 -99 V191Z",T,N,8);
      for(let i=0; i<3; ++i) {
        const progress=ez((finish-i*.14)/.71);
        const x=(i-1)*192;
        group(x,38-166*progress,.75+.1*progress,(i-1)*.09,()=>{
          assetIcon(0,0,[1,0,2][i]);
        });
      }
      path("M-345 -31 H345 L317 176 Q314 201 291 201 H-291 Q-316 201 -318 176Z",Y,N,9);
      mono("kit.zip",0,83,87);
    });
    if (finish) {
      spark(157,861,.77);
      tag(o,1305,"有声视频 + 双封面 + 文案",753,T,47,-.021);
    } else tag(o,1306,"▶ 看前 5 秒",409,T,48,-.025);
  }
  if (kind === "仓库") {
    card(91,525,841,540,37,N);
    txt("GitHub",o,636,99,W,676,"Bahnschrift");
    mono(a+" /",o,775,66,T,736);
    box(129,840,766,124,22,Y,null);
    mono(h,o,906,77,N,723);
    if (show) {
      spark(869,649,.76);
      line(220,993,220+578*g,993,T,9);
    }
    if (finish) {
      fade(u,()=>{
        tag(o,1187,"下载 ZIP  →  解压",640,T,54,-.019);
        mono("docs/demo.html",o,1326,63,N,814);
      });
    } else {
      bot(249,1233,.66,-.09,"yay");
      tag(645,1227,"搜索项目名",430,T,53,-.035);
    }
  }
  return true;
}
