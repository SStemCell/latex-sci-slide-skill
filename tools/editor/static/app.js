/* latex-sci-slide 版式工作台：画布毫米坐标 = LaTeX textblock 坐标 */
(() => {
"use strict";

const GREEK = {alpha:"α",beta:"β",gamma:"γ",delta:"δ",epsilon:"ε",varepsilon:"ε",zeta:"ζ",eta:"η",
theta:"θ",iota:"ι",kappa:"κ",lambda:"λ",mu:"μ",nu:"ν",xi:"ξ",pi:"π",rho:"ρ",sigma:"σ",tau:"τ",
upsilon:"υ",phi:"φ",varphi:"φ",chi:"χ",psi:"ψ",omega:"ω",Gamma:"Γ",Delta:"Δ",Theta:"Θ",Lambda:"Λ",
Xi:"Ξ",Pi:"Π",Sigma:"Σ",Phi:"Φ",Psi:"Ψ",Omega:"Ω",hbar:"ħ",infty:"∞",partial:"∂",nabla:"∇"};
const SYM = {approx:"≈",times:"×",cdot:"·",pm:"±",mp:"∓",leq:"≤",ge:"≥",neq:"≠",propto:"∝",
langle:"〈",rangle:"〉",gg:"≫",ll:"≪",to:"→",rightarrow:"→",leftarrow:"←",sum:"∑",prod:"∏",
int:"∫",oint:"∮",equiv:"≡",sim:"∼",simeq:"≃",in:"∈",perp:"⊥",parallel:"∥",circ:"∘",
degree:"°",prime:"′",ldots:"…",cdots:"⋯",dagger:"†",ast:"∗",sqrt:"√"};

let deck=null, pi=0, sel=null, zoom=1.3, ghost=false, stamp=0, warnList=[];
let editors={path:"",args:"-g {file}:{line}",hint:[]}, handEdited=false, textMode=false;
let pdfInfo={exists:false}, THEME=null;
let deckRev="", saveFrozen=false;   // 过期标签页保护
const LOC=new Map();          // "页:块" -> {line,end,code}
const PENDING=new Set();
let srcCache=null;
const $ = id => document.getElementById(id);
/* 主题参数（/api/meta 带回）：徽标与主色都从 theme.json / deck.meta.logo 读，不在前端写死 */
let logoT=0;                       // 徽标预览的缓存戳：改形状/换图后自增
const BRAND = () => "#"+(((THEME&&THEME.colors&&THEME.colors.brand)||"3434B4"));
/* 生效中的徽标参数：theme 默认 ← deck.meta.logo 覆盖（与引擎 logo.cfg 同序） */
function logoCfg(){
  const t=(THEME&&THEME.logo)||{}, o=(deck&&deck.meta&&deck.meta.logo)||{};
  const c=Object.assign({shape:"circle",size_mm:12.5,right_mm:5,top_mm:1.5,show:true,file:"pic/mark_navy.png"},t);
  Object.keys(o).forEach(k=>{ if(o[k]!==null && o[k]!==undefined) c[k]=o[k]; });
  return c;
}

/* ---------- 小工具 ---------- */
const esc = s => String(s==null?"":s).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;");
const attr = s => esc(s).replace(/"/g,"&quot;");
let toastT=null;
function toast(msg, bad){
  const el=$("toast"); if(!el) return;
  el.textContent=msg; el.className="toast on"+(bad?" bad":"");
  clearTimeout(toastT); toastT=setTimeout(()=>{el.className="toast"+(bad?" bad":"");},2400);
}
const hhmmss = () => new Date().toTimeString().slice(0,8);
const hhmm  = () => new Date().toTimeString().slice(0,5);
/* "2026-12-04 16:16" -> 今天显示 16:16，否则 12-04 16:16 */
function shortTime(t){
  if(!t) return "已编译";
  const today=new Date().toISOString().slice(0,10);
  if(String(t).slice(0,10)===today) return "已编译 "+String(t).slice(11);
  return "已编译 "+String(t).slice(5,16);
}
/* 图片地址：PDF 浏览器放不出来，交给 /api/preview 渲成 PNG；其余直接走静态目录 */
const isPdf = p => /\.pdf$/i.test(String(p||""));
function imgUrl(p){
  const s=String(p||"").replace(/^\/+/,"");
  return isPdf(s) ? "/api/preview?p="+encodeURIComponent(s) : "/"+encodeURI(s);
}

/* ---------- LaTeX 预览 ---------- */
function groupAt(s,j){
  if(s[j]!=="{") return null;
  let d=0;
  for(let k=j;k<s.length;k++){
    if(s[k]==="{") d++;
    else if(s[k]==="}"){ d--; if(!d) return {body:s.slice(j+1,k), end:k+1}; }
  }
  return null;
}
const DROP=["Big","big","Bigg","bigg","left","right","middle","displaystyle","textstyle",
            "limits","nolimits","bigl","bigr","Bigl","Bigr","mathstrut"];
/* 带花括号参数的「装饰型」命令：丢掉命令、保留参数内容 */
const ROMAN=["mathrm","mathbf","mathit","text","textrm","operatorname","mathcal","textbf",
             "textnormal","mathsf","operatorname*","boldsymbol","bm","vec","hat","bar",
             "tilde","dot","ddot","widehat","widetilde","mathbb","mathfrak","mathtt",
             "underline","overline","mbox","hbox","mathnormal","textup","textsl","textsc"];
function conv(s){
  let out="", i=0;
  while(i<s.length){
    const c=s[i];
    if(c==="\\"){
      if(s.substr(i,2)==="\\\\"){ out+="\n"; i+=2; continue; }
      if(s[i+1]!==undefined && ",;:! ".indexOf(s[i+1])>=0){ i+=2; continue; }  // \, \; \: \! 细空格
      const m=/^\\([A-Za-z]+)/.exec(s.slice(i));
      if(!m){ out+=s[i+1]||""; i+=2; continue; }
      const name=m[1]; const j=i+m[0].length;
      if(name==="frac"||name==="dfrac"||name==="tfrac"){
        const g1=groupAt(s,j);
        if(!g1){ out+=""; i=j; continue; }
        const g2=groupAt(s,g1.end);
        if(!g2){ out+="("+conv(g1.body)+")"; i=g1.end; continue; }
        out+="("+conv(g1.body)+")/("+conv(g2.body)+")"; i=g2.end; continue;
      }
      if(name==="sqrt"){
        const g=groupAt(s,j);
        if(g){ out+="√("+conv(g.body)+")"; i=g.end; } else { out+="√"; i=j; }
        continue;
      }
      if(ROMAN.indexOf(name)>=0){
        const g=groupAt(s,j);
        if(g){ out+=conv(g.body); i=g.end; } else { i=j; }
        continue;
      }
      if(DROP.indexOf(name)>=0){ if(name==="quad"||name==="qquad") out+="　"; i=j; continue; }
      if(name==="quad"||name==="qquad"){ out+="　"; i=j; continue; }
      if(GREEK[name]){ out+=GREEK[name]; i=j; continue; }
      if(SYM[name]){ out+=SYM[name]; i=j; continue; }
      out+=name; i=j; continue;
    }
    if(c==="{"||c==="}"){ i++; continue; }
    out+=c; i++;
  }
  return out;
}
function texToHtml(src){
  let s=String(src==null?"":src);
  s=s.replace(/\*\*(.+?)\*\*/gs,(m,a)=>'@@B@@'+a+'@@/B@@');
  s=s.replace(/\$\$?/g,"").replace(/\\\[|\\\]|\\\(|\\\)/g,"");
  s=s.replace(/\\(begin|end)\{[a-zA-Z*]+\}(\[[^\]]*\])?/g,"");
  s=s.replace(/\\\\/g,"\n").replace(/&/g,"");
  let out=conv(s);
  out=out.replace(/@@B@@(.*?)@@\/B@@/gs,'<b style="color:#c00">$1</b>');
  out=out.replace(/_\{([^{}]*)\}/g,(m,a)=>"<sub>"+a+"</sub>")
         .replace(/\^\{([^{}]*)\}/g,(m,a)=>"<sup>"+a+"</sup>")
         .replace(/_([A-Za-z0-9])/g,(m,a)=>"<sub>"+a+"</sub>")
         .replace(/\^([A-Za-z0-9+\-])/g,(m,a)=>"<sup>"+a+"</sup>");
  if(out.length > 4*Math.max(8,s.length)) return esc(String(src));
  return out;
}

/* ---------- 数据 ---------- */
const P = () => deck.pages[pi];
const boxById = id => (P().blocks||[]).find(b=>b.id===id);
const fitKey = id => (pi+1)+":"+id;
const fitOf = id => (deck.meta.fits||{})[fitKey(id)];
const mm = v => v+"mm";
const KIND={cover:"封面",content:"正文",section:"章节",thanks:"致谢"};
const TYPE={text:"正文",formula:"公式",image:"图片",table:"表格",note:"附注",rect:"色块"};

async function load(){
  const r0 = await fetch("/api/deck");
  deckRev = r0.headers.get("X-Deck-Rev") || "";
  deck = await r0.json();
  const qs = new URLSearchParams(location.search);
  const q = qs.get("p");
  pi = q ? Math.max(0, Math.min(deck.pages.length-1, parseInt(q,10)-1)) : 0;
  const s0 = qs.get("sel");                      // 深链：?p=9&sel=A1 直接选中某块
  if(s0 && (P().blocks||[]).some(b=>b.id===s0)) sel=s0;
  if(qs.get("text")==="1" && !sel) textMode=true;   // ?p=9&text=1 直接进纯文字视图
  await loadEditors();
  await refreshHand();
  fitZoom(); renderAll();
}
async function reload(keepPi){
  const old = keepPi===undefined ? pi : keepPi;
  const r0 = await fetch("/api/deck");
  deckRev = r0.headers.get("X-Deck-Rev") || "";
  deck = await r0.json();
  saveFrozen=false;
  pi = Math.min(old, deck.pages.length-1);
  LOC.clear(); srcCache=null;
  renderAll();
}
async function loadEditors(){
  try{ editors = await (await fetch("/api/editors")).json(); }catch(e){}
}
async function refreshHand(){
  try{
    const m = await (await fetch("/api/meta")).json();
    THEME = m.theme || THEME;
    handEdited = !!m.handEdited;
    applyPdf(m.pdf);
  }catch(e){ handEdited=false; }
  $("hand").style.display = handEdited ? "inline-block" : "none";
  $("btnRevert").style.display = handEdited ? "inline-block" : "none";
}
/* 刷新页面后恢复「打开 PDF」按钮与编译状态（扫的是 out/deck.pdf） */
function applyPdf(info){
  pdfInfo = info || {exists:false};
  const a=$("pdfLink"), st=$("stat");
  if(pdfInfo.exists){
    a.href="/out/deck.pdf?t="+pdfInfo.mtime;
    a.style.display="inline";
    a.title="编译于 "+pdfInfo.time;
    const t=shortTime(pdfInfo.time);
    st.textContent=t+(pdfInfo.pages?(" · "+pdfInfo.pages+" 页"):"")+(pdfInfo.stale?" · 内容已改，待重编":"");
    st.title="deck.pdf 编译于 "+pdfInfo.time;
    st.className="badge "+(pdfInfo.stale?"warnb":"ok");
  }else{
    a.style.display="none";
    st.textContent="未编译"; st.className="badge";
  }
}
function fitZoom(){
  const m=$("main"), mmPx=96/25.4;
  const avail=Math.max(320, m.clientWidth-56);
  zoom=Math.max(0.5, Math.min(2.4, avail/(160*mmPx)));
  zoom=Math.round(zoom*100)/100; $("zoom").value=zoom;
}

function renderAll(){ renderPages(); renderSlide(); renderInsp(); }

function renderPages(){
  $("pages").innerHTML =
    '<div class="tools">'+
      ['text','formula','image','table','note','rect'].map(t=>{
        return '<button data-add="'+t+'">'+TYPE[t]+'</button>';}).join("")+
    '</div>'+
    deck.pages.map((p,i)=>{
      const t=(p.title||"").slice(0,16)||(KIND[p.kind]||"未命名");
      return '<div class="pg'+(i===pi?" on":"")+'" data-pg="'+i+'" draggable="true">'+
        '<span class="no">'+(i+1)+'</span><span class="nm">'+esc(t)+'</span>'+
        '<span class="mv"><button data-mv="up" title="上移">▲</button>'+
        '<button data-mv="down" title="下移">▼</button></span></div>';
    }).join("")+
    '<div class="tools" style="margin-top:8px"><button data-addpg="content">＋ 正文页</button>'+
    '<button data-addpg="section">＋ 章节页</button></div>';
}

function previewEl(b){
  const d=document.createElement("div");
  const size=b.size|| (b.type==="note"?7.5:11.5);
  const line=(b.type==="note"?1.3:1.42);
  d.style.cssText="position:absolute;left:0;top:0;width:100%;height:100%;overflow:visible;"+
    "font-family:'Times New Roman',KaiTi,'楷体',serif;font-size:"+size+"pt;"+
    "line-height:"+(size*line)+"pt;color:#"+(b.type==="note"?"5A5A5A":"1A1A1A")+";"+
    "text-align:"+(b.align||(b.type==="formula"||b.type==="table"?"center":"left"))+";"+
    (b.type==="note"?"font-style:italic;":"")+(b.bold?"font-weight:700;":"")+
    "overflow-wrap:anywhere;";
  if(b.type==="table"){
    const head=+(b.header_rows||0);
    let h="<table style='border-collapse:collapse;font-size:"+(b.size||9)+"pt;line-height:1.2;margin:0 auto'>";
    (b.rows||[]).forEach((r,i)=>{
      h+="<tr"+(i===head-1?" style='border-bottom:0.6pt solid #000'":"")+">"+
        r.map(c=>"<td style='padding:0.8mm 2mm;white-space:nowrap;"+(i<head?"font-weight:700":"")+"'>"+texToHtml(c)+"</td>").join("")+"</tr>";
    });
    h+="</table>";
    if(b.caption) h+="<div style='font-size:7.4pt;color:#5A5A5A;margin-top:1mm'>表 "+(b._num||"")+"　"+texToHtml(b.caption)+"</div>";
    d.innerHTML=h;
  }else if(b.type==="image"){
    const ih=Math.max(8,Math.round((b.h||30)-(b.caption?5:2)));
    const holder=document.createElement("div");
    const url=imgUrl(b.path);
    holder.style.cssText="width:100%;height:"+ih+"mm;background-image:url('"+url+"');"+
      "background-size:contain;background-position:top center;background-repeat:no-repeat;";
    d.appendChild(holder);
    if(b.caption){
      const c=document.createElement("div");
      c.style.cssText="font-size:7.4pt;line-height:1.3;color:#5A5A5A;text-align:center;margin-top:0.8mm;font-style:normal";
      c.innerHTML="图 "+(b._num||"")+"　"+texToHtml(b.caption); d.appendChild(c);
    }
  }else if(b.type==="formula"){
    d.innerHTML="<div style='white-space:pre-wrap'>"+texToHtml(b.tex||"")+"</div>";
  }else{
    d.innerHTML="<div style='white-space:pre-wrap'>"+texToHtml(b.text||"")+"</div>";
  }
  return d;
}

function chrome(){
  const p=P(), meta=deck.meta||{}, frag=document.createDocumentFragment();
  if(p.kind==="cover"){
    const box=document.createElement("div");
    box.className="chrome"; box.style.cssText="top:26mm;left:7mm;width:146mm;height:34mm;background:"+BRAND()+";border-radius:2mm;pointer-events:none;display:flex;flex-direction:column;justify-content:center;align-items:center;color:#fff";
    box.innerHTML="<div style='font-size:20pt'>"+texToHtml(meta.title||"")+"</div>"+
      "<div style='font-size:12pt;margin-top:2mm;opacity:.92'>"+texToHtml(meta.subtitle||"")+"</div>";
    frag.appendChild(box);
  }
  {
    const bar=document.createElement("div"); bar.className="chrome bar";
    const label=(p.kind==="cover"||p.kind==="thanks")?"":texToHtml(p.title||"");
    bar.innerHTML="<div class='t'>"+label+"</div>";
    frag.appendChild(bar);
  }
  const lc=logoCfg();
  if(lc.show!==false){
    const img=document.createElement("img");
    img.src="/api/logo?t="+logoT;
    const sz=+(lc.size_mm||12.5), rt=+(lc.right_mm!=null?lc.right_mm:5), tp=+(lc.top_mm!=null?lc.top_mm:1.5);
    img.style.cssText="position:absolute;right:"+rt+"mm;top:"+tp+"mm;width:"+sz+"mm;height:"+sz+"mm;pointer-events:none";
    frag.appendChild(img);
  }
  const foot=document.createElement("div"); foot.className="chrome foot";
  foot.innerHTML="<div class='r1'><span>"+esc(meta.author)+"</span><span>"+esc(meta.institute)+"</span></div>"+
    "<div class='r2'><span>"+esc(meta.title)+"</span><span>"+(pi+1)+" / "+deck.pages.length+"</span></div>";
  frag.appendChild(foot);
  return frag;
}

function renderSlide(){
  const slide=$("slide"); slide.innerHTML='<div class="grid"></div>';
  if(ghost){
    const im=document.createElement("img");
    im.src="/out/page-"+(pi+1)+".png?t="+stamp;
    im.style.cssText="position:absolute;inset:0;width:160mm;height:90mm";
    slide.appendChild(im);
  }else{
    slide.appendChild(chrome());
  }
  (P().blocks||[]).forEach(b=>slide.appendChild(boxEl(b)));
  const wr=$("stagewrap"); wr.style.transform="scale("+zoom+")";
  wr.style.width=(160*zoom)+"mm"; wr.style.height=(90*zoom)+"mm";
}

function boxEl(b){
  const el=document.createElement("div");
  el.className="box"+(sel===b.id?" on":"");
  el.dataset.id=b.id;
  el.style.left=mm(b.x||0); el.style.top=mm(b.y||0); el.style.width=mm(b.w||40);
  const f0=fitOf(b.id);
  const h=Math.max(f0||+(b.h||0)||2, 2);
  el.style.height=mm(h);
  if(b.type==="rect"){
    el.style.background=BRAND();
  }else{
    el.appendChild(previewEl(b));
  }
  const f=fitOf(b.id);
  if(f){
    const line=document.createElement("div");
    line.style.cssText="position:absolute;left:0;right:0;top:"+f+"mm;border-top:1px dashed #e2a33a;pointer-events:none";
    const lab=document.createElement("span");
    lab.textContent="LaTeX "+f.toFixed(1)+"mm";
    lab.style.cssText="position:absolute;right:0;top:0;transform:translateY(-100%);font:9px/1.3 sans-serif;color:#e2a33a;background:#fff;padding:0 2px";
    line.appendChild(lab); el.appendChild(line);
  }
  const tag=document.createElement("span"); tag.className="tag";
  tag.textContent=b.id+" · "+(TYPE[b.type]||b.type)+
    (f? " · "+f.toFixed(1)+"mm":"")+(f>0&&f>(b.h||0)+0.5?" ⚠":"");
  el.appendChild(tag);
  if(sel===b.id) ["nw","n","ne","e","se","s","sw","w"].forEach(k=>{
    const hd=document.createElement("div"); hd.className="h "+k; hd.dataset.h=k; el.appendChild(hd);});
  return el;
}

/* ---------- 拖动 ---------- */
let drag=null;
document.addEventListener("pointerdown",e=>{
  const hd=e.target.closest(".h"), el=e.target.closest(".box");
  if(!el){ if(e.target.closest(".slide")){ sel=null; textMode=false; renderSlide(); renderInsp(); } return; }
  const b=boxById(el.dataset.id); if(!b) return;
  sel=b.id; textMode=false; renderSlide(); renderInsp();
  const r=$("slide").getBoundingClientRect();
  drag={mode:hd?hd.dataset.h:"move",id:b.id,sx:e.clientX,sy:e.clientY,
        x:b.x||0,y:b.y||0,w:b.w||40,h:b.h||10,k:160/r.width};
  e.preventDefault();
});
document.addEventListener("pointermove",e=>{
  if(!drag) return;
  const dx=(e.clientX-drag.sx)*drag.k, dy=(e.clientY-drag.sy)*drag.k;
  const b=boxById(drag.id); if(!b) return;
  b.auto=false;
  let x=drag.x+drag.w, y=drag.y+drag.h;
  if(drag.mode==="move"){
    x=Math.round((drag.x+dx)*2)/2; y=Math.round((drag.y+dy)*2)/2;
    b.x=Math.max(-5,Math.min(160,x)); b.y=Math.max(-5,Math.min(90,y));
  }else{
    let l=drag.x,t=drag.y,r=drag.x+drag.w,bt=drag.y+drag.h;
    if(drag.mode.includes("w")) l=drag.x+dx;
    if(drag.mode.includes("e")) r=drag.x+drag.w+dx;
    if(drag.mode.includes("n")) t=drag.y+dy;
    if(drag.mode.includes("s")) bt=drag.y+drag.h+dy;
    b.x=Math.round(l*2)/2; b.y=Math.round(t*2)/2;
    b.w=Math.max(6,Math.round((r-l)*2)/2); b.h=Math.max(3,Math.round((bt-t)*2)/2);
  }
  renderSlide(); renderInsp(); scheduleSave();
});
document.addEventListener("pointerup",()=>{ if(drag){ drag=null; save(); } });

/* Ctrl/Cmd+S 保存 */
document.addEventListener("keydown",e=>{
  if((e.ctrlKey||e.metaKey) && (e.key||"").toLowerCase()==="s"){
    e.preventDefault(); e.stopPropagation();
    saveNow(); return;
  }
},true);

document.addEventListener("keydown",e=>{
  if(!sel || ["INPUT","TEXTAREA","SELECT"].includes(e.target.tagName)) return;
  const b=boxById(sel); if(!b) return;
  const st=e.shiftKey?5:0.5; let hit=true; b.auto=false;
  if(e.key==="ArrowLeft") b.x=+(b.x-st).toFixed(1);
  else if(e.key==="ArrowRight") b.x=+(b.x+st).toFixed(1);
  else if(e.key==="ArrowUp") b.y=+(b.y-st).toFixed(1);
  else if(e.key==="ArrowDown") b.y=+(b.y+st).toFixed(1);
  else if(e.key==="Delete"||e.key==="Backspace") delBox(sel);
  else if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==="d") dupBox(sel);
  else hit=false;
  if(hit){ e.preventDefault(); renderSlide(); renderInsp(); scheduleSave(); }
});

/* ---------- 检查器 ---------- */
function renderInsp(){
  if(sel && boxById(sel)) return renderBlockInsp();
  if(textMode) return renderTextInsp();
  return renderPageInsp();
}

function renderPageInsp(){
  const p=P(), meta=deck.meta||{}, kind=p.kind||"content";
  let h='<div class="card"><div class="ttl2">本页 <span class="badge">第 '+(pi+1)+' 页 · '+(KIND[kind]||kind)+'</span></div>';
  if(kind==="cover"||kind==="thanks"){
    h+='<div class="hint">这一页的标题由「全局信息 → 题目」决定，不单独设。</div>';
  }else{
    h+='<input data-pf="title" value="'+attr(p.title||"")+'" placeholder="一句可判真假的结论（≤26 字）">'+
       '<div class="hint">标题是结论、不是栏目名；长于 26 字会把标题栏挤成两行。</div>';
  }
  h+='</div>';

  h+='<div class="sec"><h4>内容提示词 · 这一页应该有什么</h4>'+
     '<textarea data-pf="prompt" rows="5" placeholder="例如：先给结论，再用一张表说明三组样品的能标；不要展开公式。">'+esc(p.prompt||"")+'</textarea>'+
     '<div class="hint">AI 迭代内容时以这段为准；它会写进 <code>大纲.md</code> 的同页段落。</div></div>';

  h+='<div class="sec"><h4>讲稿 · 现场怎么说</h4>'+
     '<textarea data-pf="notes" rows="4" placeholder="指路 / 过渡 / 口径，不写逐字稿">'+esc(p.notes||"")+'</textarea></div>';

  h+='<div class="card"><div class="ttl2">全局信息 <span class="badge">封面 + 每页页脚</span></div>'+
     '<div class="fld w"><label>题目</label><input data-mf="title" value="'+attr(meta.title||"")+'"></div>'+
     '<div class="fld w"><label>副题</label><input data-mf="subtitle" value="'+attr(meta.subtitle||"")+'"></div>'+
     '<div class="fld w"><label>作者</label><input data-mf="author" value="'+attr(meta.author||"")+'"></div>'+
     '<div class="fld w"><label>单位</label><input data-mf="institute" value="'+attr(meta.institute||"")+'"></div>'+
     '<div class="fld w"><label>日期</label><input data-mf="date" value="'+attr(meta.date||"")+'"></div>'+
     '<div class="hint">改一次，封面与全篇页脚（左下作者、右下单位）同步变。</div></div>';

  const lc=logoCfg();
  const shapes=[["circle","圆形"],["square","方形"],["rounded","圆角"]];
  h+='<div class="card"><div class="ttl2">徽标 <span class="badge">全篇同步</span></div>'+
     '<div class="fld w"><label>形状</label><div class="seg" style="flex:1">'+
       shapes.map(([v,n])=>'<button data-shape="'+v+'" class="'+((lc.shape||"circle")===v?"on":"")+'">'+n+'</button>').join("")+
     '</div></div>'+
     '<div class="fld w"><label>大小</label>'+
       '<input type="range" min="6" max="20" step="0.5" data-lsize value="'+(+(lc.size_mm||12.5))+'">'+
       '<span class="u" id="lsize">'+(+(lc.size_mm||12.5)).toFixed(1)+'mm</span></div>'+
     '<div class="chk"><label><input type="checkbox" data-lshow '+(lc.show!==false?"checked":"")+'> 显示徽标</label></div>'+
     '<div class="tools"><button data-t="logo-pick">换图片…</button>'+
       '<button data-t="logo-reset" class="sm">恢复默认</button></div>'+
     '<div class="hint">改形状/大小/图片，全篇所有页同步；图片会拷进项目 <code>pic/</code>。'+
     '大于 13.5mm 会压到正文区（体检会报），需要同时把 <code>layout.body_top</code> 下移。</div></div>';

  h+='<div class="card"><div class="ttl2">排版 <span class="badge">交回 LaTeX</span></div>'+
     '<div class="tools"><button data-t="al-page" class="pri">LaTeX 自动排版本页</button></div>'+
     '<div class="tools"><button data-t="al-all">整篇自动排版</button></div>'+
     '<div class="hint">本页<b>所有</b>块都会按「从上到下、窄块并排」重排——包括你拖过的，'+
     '不存在锁定。想保住某页的现状就别点它。</div></div>';

  h+='<div class="card"><div class="ttl2">文字 <span class="badge">大纲.md</span></div>'+
     '<div class="tools"><button data-t="textmode" class="pri">编辑本页文字</button>'+
     '<button data-t="outline">看大纲</button></div>'+
     '<div class="hint">一处改全部文字块；保存后 <code>大纲.md</code> 自动跟着更新。</div></div>';

  if(warnList.length){
    h+='<div class="sec"><h4>体检</h4><div class="warnlist">'+warnList.map(w=>"· "+esc(w)).join("<br>")+'</div></div>';
  }
  const el=$("insp"); el.innerHTML=h; bindPageInsp(el);
}

/* 纯文字视图：把本页所有文字块列成一列，直接改 */
function renderTextInsp(){
  const p=P();
  let h='<div class="card"><div class="ttl2">第 '+(pi+1)+' 页 · 文字 '+
        '<span class="badge">改完自动存</span></div>'+
        '<div class="tools"><button data-t="textmode">← 回到排版</button>'+
        '<button data-t="outline">看大纲.md</button></div></div>';
  const blocks=(p.blocks||[]).slice().sort((a,b)=>(a.y||0)-(b.y||0)||(a.x||0)-(b.x||0));
  if(!blocks.length) h+='<div class="empty">本页还没有块</div>';
  blocks.forEach(b=>{
    if(b.type==="text"||b.type==="note"){
      h+='<div class="sec"><h4>'+b.id+' · '+TYPE[b.type]+'</h4>'+
         '<textarea data-tb="'+b.id+'" rows="'+(b.type==="note"?3:6)+'">'+esc(b.text||"")+'</textarea></div>';
    }else if(b.type==="formula"){
      h+='<div class="sec"><h4>'+b.id+' · 公式（不写 $ 定界符）</h4>'+
         '<textarea data-tb="'+b.id+'" rows="3">'+esc(b.tex||"")+'</textarea></div>';
    }else if(b.type==="image"){
      h+='<div class="sec"><h4>'+b.id+' · 图片</h4>'+
         '<div class="hint" style="margin:0 0 4px">图注（一句结论，会自动编号）</div>'+
         '<textarea data-tc="'+b.id+'" rows="2">'+esc(b.caption||"")+'</textarea></div>';
    }else if(b.type==="table"){
      h+='<div class="sec"><h4>'+b.id+' · 表格</h4>'+
         '<div class="hint" style="margin:0 0 4px">表注</div>'+
         '<textarea data-tc="'+b.id+'" rows="2">'+esc(b.caption||"")+'</textarea>'+
         '<div class="hint">单元格请回排版视图，在画布右侧逐格改。</div></div>';
    }
  });
  const el=$("insp"); el.innerHTML=h;
  el.querySelectorAll("[data-tb]").forEach(t=>{
    t.addEventListener("input",()=>{
      const b=boxById(t.dataset.tb); if(!b) return;
      if(b.type==="formula") b.tex=t.value; else b.text=t.value;
      LOC.delete(fitKey(b.id)); srcCache=null;
      renderSlide(); scheduleSave();
    });
  });
  el.querySelectorAll("[data-tc]").forEach(t=>{
    t.addEventListener("input",()=>{
      const b=boxById(t.dataset.tc); if(!b) return;
      b.caption=t.value; renderSlide(); scheduleSave();
    });
  });
  el.querySelectorAll("[data-t]").forEach(btn=>btn.onclick=()=>{
    if(btn.dataset.t==="textmode"){ textMode=false; renderInsp(); return; }
    if(btn.dataset.t==="outline") return viewOutline();
  });
}

function bindPageInsp(el){
  el.querySelectorAll("[data-pf]").forEach(inp=>{
    inp.addEventListener("input",()=>{
      const k=inp.dataset.pf;
      P()[k]=inp.value;
      if(k==="title") renderPages();
      renderSlide(); scheduleSave();
    });
  });
  el.querySelectorAll("[data-mf]").forEach(inp=>{
    inp.addEventListener("input",()=>{
      deck.meta=deck.meta||{};
      deck.meta[inp.dataset.mf]=inp.value;
      renderSlide(); scheduleSave();
    });
  });
  el.querySelectorAll("[data-shape]").forEach(b=>{
    b.onclick=()=>setLogo({shape:b.dataset.shape});
  });
  const lsz=el.querySelector("[data-lsize]");
  if(lsz) lsz.addEventListener("input",()=>{
    deck.meta=deck.meta||{};
    deck.meta.logo=Object.assign({},deck.meta.logo||{},{size_mm:+lsz.value});
    const lab=$("lsize"); if(lab) lab.textContent=(+lsz.value).toFixed(1)+"mm";
    renderSlide(); scheduleSave();
  });
  const lsh=el.querySelector("[data-lshow]");
  if(lsh) lsh.onchange=()=>setLogo({show:lsh.checked});

  el.querySelectorAll("[data-t]").forEach(btn=>{
    btn.onclick=()=>{
      const t=btn.dataset.t;
      if(t==="logo-pick") return pickLogo();
      if(t==="logo-reset") return setLogo(null, true);
      if(t==="al-page") return autoLayout([pi+1]);
      if(t==="al-all")  return autoLayout("all");
      if(t==="textmode"){ textMode=true; renderInsp(); return; }
      if(t==="outline") return viewOutline();
    };
  });
}

function renderBlockInsp(){
  const b=boxById(sel); const el=$("insp");
  const f=(k,lab,val,st,un)=>'<div class="fld"><label>'+lab+'</label>'+
    '<input data-f="'+k+'" type="number" step="'+(st||0.5)+'" value="'+(val==null?"":val)+'">'+
    (un?'<span class="u">'+un+'</span>':'')+'</div>';
  let h='<div class="sec"><h4>位置与尺寸 · '+b.type+'</h4><div class="row">'+
    f("x","X",b.x)+f("y","Y",b.y)+f("w","宽",b.w)+f("h","高",b.h)+'</div>';
  const fit=fitOf(b.id);
  h+='<div style="color:var(--dim);font-size:12px;display:flex;gap:8px;align-items:center;flex-wrap:wrap">实测：'+
     (fit?("<b style='color:"+(fit>(b.h||0)+0.5?"#ff9d9d":"#7ddc94")+"'>"+fit.toFixed(1)+" mm</b>"):"未编译")+
     (fit?'<button data-t="fit" class="sm">按实测设高</button>':'')+
     (fit&&b.y+fit>81.5?'<span class="badge bad">超出下沿</span>':'')+'</div></div>';

  if(b.type!=="rect"){
    const size=b.size||(b.type==="note"?7.5:b.type==="table"?9:11.5);
    h+='<div class="sec"><h4>排版</h4><div class="row">'+f("size","字号",size,0.5,"pt")+'</div>'+
      '<div class="fld"><label>对齐</label><div class="seg" style="flex:1">'+
      ["left","center","right"].map(a=>'<button data-al="'+a+'" class="'+((b.align||"left")===a?"on":"")+'">'+
      ({left:"左",center:"中",right:"右"})[a]+'</button>').join("")+'</div></div>'+
      (b.type==="text"?'<div class="chk"><label><input type="checkbox" data-f="bold" '+(b.bold?"checked":"")+'>加粗</label></div>':'')+
      '</div>';
  }

  if(b.type==="text"||b.type==="note"){
    h+='<div class="sec"><h4>内容（LaTeX）</h4><textarea data-f="text" rows="7">'+
       esc(b.text||"")+'</textarea>'+
       '<div class="hint">行内公式直接写 $T_{\\mathrm{c}}$；**重点** 自动变红色加粗；空行分段。</div></div>';
  }
  if(b.type==="formula"){
    h+='<div class="sec"><h4>公式（LaTeX）</h4><textarea data-f="tex" rows="5">'+
       esc(b.tex||"")+'</textarea>'+
       '<div class="hint">不要写 $ 定界符；多行用 \\\\ 换行、&amp; 对齐。</div></div>';
  }
  if(b.type==="image"){
    h+='<div class="sec"><h4>图片</h4>'+
       '<div class="fld"><label>路径</label><input data-f="path" value="'+attr(b.path||"")+'"></div>'+
       '<div class="tools"><button data-t="pickimg" class="pri sm">选择图片…</button>'+
       '<button data-t="fitimg" class="sm">按原比例适配</button></div>'+
       (isPdf(b.path)?'<div class="hint" style="color:#7ddc94">矢量图（PDF）：编译时原样嵌入，不栅格化</div>'
                     :'<div class="hint">支持 PDF（矢量，推荐）/ PNG / JPG。换图会复制进 <code>figures/</code>。</div>')+
       '<div class="fld"><label>图注</label><input data-f="caption" value="'+attr(b.caption||"")+'"></div></div>';
  }
  if(b.type==="table"){
    const rows=b.rows||[];
    h+='<div class="sec"><h4>表格</h4>'+
      '<div class="row"><div class="fld"><label>列格式</label><input data-f="colspec" value="'+attr(b.colspec||"lccc")+'"></div>'+
      '<div class="fld"><label>表头</label><input data-f="header_rows" type="number" step="1" value="'+(b.header_rows||0)+'"></div></div>'+
      '<div class="fld"><label>表注</label><input data-f="caption" value="'+attr(b.caption||"")+'"></div>'+
      '<div class="tools"><button data-t="row+">＋行</button><button data-t="row-">－行</button>'+
      '<button data-t="col+">＋列</button><button data-t="col-">－列</button></div>'+
      '<table class="grid">'+rows.map((r,ri)=>'<tr>'+r.map((c,ci)=>
        '<td><input data-cell="'+ri+','+ci+'" value="'+attr(c)+'"></td>').join("")+'</tr>').join("")+
      '</table></div>';
  }

  /* 源码定位 */
  h+='<div class="card" id="srccard"><div class="ttl2">源码 <span class="badge" id="srcline">定位中…</span></div>'+
     '<div class="tools"><button data-t="goto" class="pri sm">查看（只读）</button>'+
     '<button data-t="editide" class="sm">用 IDE 修改</button></div>'+
     '<div class="fld w"><label>程序</label><input data-ed="path" value="'+attr(editors.path||"")+'" placeholder="还没选：点「浏览…」"></div>'+
     '<div class="tools"><button data-t="pick" class="sm">浏览…</button>'+
     '<button data-t="saveed" class="sm">存为默认</button></div>'+
     '<div class="fld w"><label>参数</label><input data-ed="args" value="'+attr(editors.args||"-g {file}:{line}")+'"></div>'+
     ((editors.args||"").indexOf("{line}")<0?'<div class="hint" style="color:#ffd479">参数里没有 {line}：能打开文件，但不会跳到那一行。VS Code / Cursor 用 <code>-g {file}:{line}</code></div>':'')+
     '<div class="hint">默认留空，由你指定 .exe（<code>code</code> 这类命令常被别的 IDE 抢占）。'+
     '参数里 <code>{file}</code>、<code>{line}</code> 会被替换；带行号的一般是 <code>-g {file}:{line}</code>。</div></div>';

  h+='<div class="sec"><h4>本页</h4><div class="tools">'+
     '<button data-t="al-page" class="sm">LaTeX 自动排版本页</button>'+
     '<button data-t="editpage" class="sm">改标题与全局信息</button></div></div>';

  h+='<div class="sec"><div class="tools"><button data-t="dup">复制</button>'+
     '<button data-t="del" style="border-color:#5a2b2b">删除</button></div></div>';
  el.innerHTML=h; bindBlockInsp(el);
  ensureLocate();
}

function bindBlockInsp(el){
  el.querySelectorAll("[data-f]").forEach(inp=>{
    inp.addEventListener("input",()=>{
      const b=boxById(sel); if(!b) return;
      const k=inp.dataset.f;
      let v=inp.type==="checkbox"?inp.checked:inp.value;
      if(inp.type==="number") v=parseFloat(v);
      b[k]=v;
      if(k!=="text"&&k!=="tex"&&k!=="caption") renderSlide();
      LOC.delete(fitKey(sel)); srcCache=null;
      scheduleSave();
    });
  });
  el.querySelectorAll("[data-al]").forEach(btn=>btn.onclick=()=>{
    const b=boxById(sel); b.align=btn.dataset.al; renderSlide(); renderInsp(); scheduleSave();});
  el.querySelectorAll("[data-cell]").forEach(inp=>inp.oninput=()=>{
    const b=boxById(sel); const [r,c]=inp.dataset.cell.split(",").map(Number);
    b.rows[r][c]=inp.value; renderSlide(); scheduleSave();});
  el.querySelectorAll("[data-ed]").forEach(inp=>{
    const k=inp.dataset.ed;
    inp.addEventListener("input",()=>{ editors[k]=inp.value; });
    inp.addEventListener("change",()=>saveEditors());
  });
  el.querySelectorAll("[data-t]").forEach(btn=>btn.onclick=async()=>{
    const b=boxById(sel), t=btn.dataset.t;
    if(t==="del") return delBox(b.id);
    if(t==="dup") return dupBox(b.id);
    if(t==="al-page") return autoLayout([pi+1]);
    if(t==="editpage"){ sel=null; textMode=false; renderSlide(); renderInsp(); return; }
    if(t==="fit"){ b.h=Math.round((fitOf(b.id)||b.h)*10)/10; renderSlide(); renderInsp(); return save(); }
    if(t==="saveed"){ await saveEditors(); return toast("已存为默认打开方式"); }
    if(t==="pickimg"){
      const r=await (await fetch("/api/image/pick",{method:"POST"})).json();
      if(!r.ok) return toast(r.error||"没选到图片", true);
      return applyImage(r.path);
    }
    if(t==="fitimg"){ return fitImage(b); }
    if(t==="pick"){
      const r=await (await fetch("/api/pick-editor",{method:"POST"})).json();
      if(r.ok){
        editors.path=r.path;
        const inp=el.querySelector('[data-ed="path"]'); if(inp) inp.value=r.path;
        await saveEditors(); toast("已选：" + r.path.split(/[\\/]/).pop());
      }else toast(r.error||"没选到程序，可直接粘贴路径", true);
      return;
    }
    if(t==="goto"||t==="editide"){
      const loc=await ensureLocate();
      if(!loc) return toast("还没定位到这一块：先点一次「生成 PDF」更稳", true);
      if(t==="goto") return viewLoc(loc);
      if(!(editors.path||"").trim()){
        const inp=el.querySelector('[data-ed="path"]');
        if(inp){ inp.focus(); inp.scrollIntoView({block:"center"}); }
        return toast("先在下面指定编辑器程序（点「浏览…」）", true);
      }
      return openIDE(loc);
    }
    if(!b.rows) b.rows=[["","",""],["","",""]];
    if(t==="row+") b.rows.push(new Array(b.rows[0].length).fill(""));
    if(t==="row-"&&b.rows.length>1) b.rows.pop();
    if(t==="col+") b.rows.forEach(r=>r.push(""));
    if(t==="col-"&&b.rows[0].length>1) b.rows.forEach(r=>r.pop());
    renderSlide(); renderInsp(); save();});
}

/* ---------- 徽标 ---------- */
async function setLogo(patch, reset){
  deck.meta=deck.meta||{};
  if(reset) delete deck.meta.logo;
  else deck.meta.logo=Object.assign({},deck.meta.logo||{},patch||{});
  renderInsp(); renderSlide();
  await save();
  logoT=Date.now(); renderSlide();
}
async function pickLogo(){
  const r=await (await fetch("/api/logo/pick",{method:"POST"})).json();
  if(!r.ok) return toast(r.error||"没有选择文件", true);
  const j=await (await fetch("/api/logo",{method:"POST",headers:{"content-type":"application/json"},
    body:JSON.stringify({src:r.path})})).json();
  if(!j.ok) return toast("载入失败："+(j.error||""), true);
  if(j.rev) deckRev=j.rev;
  deck.meta=deck.meta||{};
  deck.meta.logo=Object.assign({},deck.meta.logo||{},{file:j.path});
  logoT=Date.now(); renderInsp(); renderSlide();
  toast("已换徽标："+String(j.path).split("/").pop());
}

async function applyImage(src){
  const r=await (await fetch("/api/image",{method:"POST",headers:{"content-type":"application/json"},
    body:JSON.stringify({src:src})})).json();
  if(!r.ok) return toast("载入失败："+(r.error||""), true);
  const b=boxById(sel); if(!b) return;
  b.path=r.path;
  b.h=Math.round((b.w||60)*(r.h/r.w)*10)/10 + (b.caption?5:0);
  LOC.clear(); srcCache=null;
  renderSlide(); renderInsp(); save();
  toast((r.vector?"已换为矢量图：":"已换图：")+r.path.split("/").pop());
}
async function fitImage(b){
  if(!b.path) return toast("先选一张图", true);
  const r=await (await fetch("/api/imgsize?p="+encodeURIComponent(String(b.path).replace(/^\/+/,"")))).json();
  if(!r.ok) return toast("读不到这张图的尺寸："+(r.error||""), true);
  b.h=Math.round((b.w||60)*(r.h/r.w)*10)/10 + (b.caption?5:0);
  renderSlide(); renderInsp(); save();
  toast("已按 "+r.w.toFixed(0)+"×"+r.h.toFixed(0)+" 的比例设高");
}
async function saveEditors(){
  await fetch("/api/editors",{method:"POST",headers:{"content-type":"application/json"},
    body:JSON.stringify({path:editors.path||"", args:editors.args||""})});
}

/* ---------- 源码定位 ---------- */
async function ensureLocate(){
  if(!sel) return null;
  const key=fitKey(sel);
  if(LOC.has(key)) { paintLoc(LOC.get(key)); return LOC.get(key); }
  if(PENDING.has(key)) return null;
  PENDING.add(key);
  await save();
  let loc=null;
  try{
    const r=await fetch("/api/line?p="+(pi+1)+"&id="+encodeURIComponent(sel));
    const j=await r.json();
    if(j.ok){ loc=j; LOC.set(key,j); srcCache={tex:j.tex, file:j.file}; paintLoc(j); }
  }catch(e){}
  PENDING.delete(key);
  if(!loc){ const el=$("srcline"); if(el) el.textContent="无对应源码"; }
  return loc;
}
function paintLoc(loc){
  const el=$("srcline");
  if(el) el.textContent="第 "+loc.line+(loc.end>loc.line?"–"+loc.end:"")+" 行";
}
function viewLoc(loc){
  openDrawer("deck.tex","第 "+loc.line+(loc.end>loc.line?"–"+loc.end:"")+" 行 · 只看不改");
  renderSrc((srcCache&&srcCache.tex)||loc.tex||"", loc.line, loc.end);
}
async function openIDE(loc){
  const r=await fetch("/api/open",{method:"POST",headers:{"content-type":"application/json"},
    body:JSON.stringify({line:loc.line})});
  const j=await r.json();
  if(!j.ok) return toast("打开失败："+(j.error||"未找到编辑器"), true);
  if(j.warn) toast(j.warn, true);
  else toast("已用 "+(j.editor||"编辑器")+" 打开 deck.tex 第 "+loc.line+" 行");
}
function openDrawer(title, info){
  $("drawer").classList.add("open");
  if(title) $("srcTitle").textContent=title;
  if(info!==undefined) $("srcInfo").textContent=info;
}
function renderSrc(tex, from, to){
  const lines=String(tex||"").split("\n");
  $("src").innerHTML=lines.map((l,i)=>{
    const n=i+1, on=from&&n>=from&&n<=to;
    return '<div class="sr'+(on?' hl':'')+'"><span class="g">'+n+'</span><span class="c">'+esc(l)+'</span></div>';
  }).join("");
  const hit=$("src").querySelector(".sr.hl");
  if(hit) hit.scrollIntoView({block:"center"});
  else $("src").scrollTop=0;
}
async function viewOutline(){
  const r=await (await fetch("/api/outline")).json();
  openDrawer("大纲.md","自动生成 · 全文 "+(r.text||"").split("\n").length+" 行");
  renderSrc(r.text||"", 0, 0);
}

/* ---------- 自动排版 ---------- */
async function autoLayout(pages){
  const st=$("stat");
  st.textContent="按 LaTeX 重排中…"; st.className="badge";
  await save();
  const r=await (await fetch("/api/autolayout",{method:"POST",headers:{"content-type":"application/json"},
    body:JSON.stringify({pages:pages})})).json();
  if(!r.ok){ st.textContent="重排失败"; st.className="badge bad"; return toast("重排失败："+(r.error||""), true); }
  deck.meta=deck.meta||{}; deck.meta.fits=r.fits||{};
  if(r.rev) deckRev=r.rev;
  stamp=Date.now(); warnList=r.warnings||[]; handEdited=false;
  st.textContent="已重排 "+r.blocks+" 块 · "+r.seconds+"s"+(warnList.length?" · "+warnList.length+" 条提醒":"");
  st.className="badge "+(warnList.length?"":"ok");
  $("hand").style.display="none"; $("btnRevert").style.display="none";
  await reload(pi);
  toast(pages==="all"?("整篇 "+r.blocks+" 块已交给 LaTeX"):("本页 "+r.blocks+" 块已交给 LaTeX"));
}

/* ---------- 增删 ---------- */
function uid(p){ return (p||"b")+Math.random().toString(36).slice(2,5); }
document.addEventListener("click",e=>{
  const add=e.target.closest("[data-add]");
  if(add){
    const t=add.dataset.add;
    const base={id:uid(t[0].toUpperCase()),type:t,x:7,y:12,w:146,h:12,auto:false};
    const preset={
      text:Object.assign(base,{text:"在此输入文字，行内公式写 $T_{\\mathrm{c}}$，**重点** 自动红色加粗。"}),
      formula:Object.assign(base,{w:146,h:14,tex:"T_{\\mathrm{c}}=\\frac{2\\Delta}{k_{\\mathrm{B}}\\ln 2}"}),
      image:Object.assign(base,{w:60,h:36,path:"figures/fig1.png"}),
      table:Object.assign(base,{w:146,h:26,header_rows:1,colspec:"lccc",
        rows:[["列一","列二","列三"],["$x$","$y$","$z$"],["1","2","3"]]}),
      note:Object.assign(base,{w:146,h:6,text:"注：口径 / 出处 / 单位"}),
      rect:Object.assign(base,{x:7,y:50,w:40,h:0.8})
    }[t];
    P().blocks.push(preset); sel=preset.id; textMode=false; renderSlide(); renderInsp(); save(); return;
  }
  const pg=e.target.closest("[data-pg]");
  if(pg){ pi=+pg.dataset.pg; sel=null; textMode=false; renderAll(); return; }
  const ap=e.target.closest("[data-addpg]");
  if(ap){
    const kind=ap.dataset.addpg;
    deck.pages.splice(deck.pages.length-(deck.pages[-1]&&deck.pages[deck.pages.length-1].kind==="thanks"?1:0),0,
      {kind:kind,title:kind==="section"?"新的章节":"新的结论句标题",prompt:"",notes:"",blocks:[]});
    pi=deck.pages.length-1; sel=null; textMode=false; renderAll(); save(); return;
  }
});
let dragIdx=null;
/* fits 是按「页号:块号」存的，页序一变就全部错位（会把别的页的实测高度套上来）。
   这里跟着页序重映射一遍，否则重排之后体检会报一堆假重叠。 */
function remapFits(from,to){
  const n=deck.pages.length, fits=deck.meta&&deck.meta.fits;
  if(!fits) return;
  const perm=[...Array(n).keys()];
  const [mv]=perm.splice(from,1);
  perm.splice(to,0,mv);
  const toNew={}; perm.forEach((oldIdx,k)=>{ toNew[oldIdx+1]=k+1; });
  const nf={};
  Object.keys(fits).forEach(k=>{
    const ix=k.indexOf(':'), p=+k.slice(0,ix), id=k.slice(ix+1);
    if(toNew[p]) nf[toNew[p]+':'+id]=fits[k];
  });
  deck.meta.fits=nf;
}
function movePage(from,to){
  if(from===to||to<0||to>=deck.pages.length) return;
  remapFits(from,to);
  const [pg]=deck.pages.splice(from,1);
  deck.pages.splice(to,0,pg);
  if(pi===from) pi=to;
  else if(from<pi&&to>=pi) pi--;
  else if(from>pi&&to<=pi) pi++;
  dragIdx=null;
  LOC.clear();
  renderAll(); save();
}
(function bindPageDnD(){
  const box=$("pages");
  box.addEventListener("dragstart",e=>{
    const el=e.target.closest(".pg"); if(!el) return;
    dragIdx=+el.dataset.pg; e.dataTransfer.effectAllowed="move";
    e.dataTransfer.setData("text/plain",String(dragIdx));
    el.classList.add("dragging");
  });
  box.addEventListener("dragend",()=>{
    dragIdx=null;
    box.querySelectorAll(".pg").forEach(x=>x.classList.remove("dragging","dropbefore","dropafter"));
  });
  box.addEventListener("dragover",e=>{
    if(dragIdx===null) return;
    const el=e.target.closest(".pg"); if(!el) return;
    e.preventDefault(); e.dataTransfer.dropEffect="move";
    const r=el.getBoundingClientRect(), after=(e.clientY-r.top)>r.height/2;
    box.querySelectorAll(".pg").forEach(x=>x.classList.remove("dropbefore","dropafter"));
    el.classList.add(after?"dropafter":"dropbefore");
  });
  box.addEventListener("drop",e=>{
    const el=e.target.closest(".pg"); if(!el||dragIdx===null) return;
    e.preventDefault();
    const target=+el.dataset.pg;
    const r=el.getBoundingClientRect(), after=(e.clientY-r.top)>r.height/2;
    let to=after?target+1:target;
    if(dragIdx<to) to--;
    movePage(dragIdx,to);
  });
})();
document.addEventListener("click",e=>{
  const mv=e.target.closest("[data-mv]"); if(!mv) return;
  e.stopImmediatePropagation(); e.preventDefault();
  const pg=mv.closest("[data-pg]"); const i=+pg.dataset.pg;
  movePage(i, mv.dataset.mv==="up"?i-1:i+1);
});

function delBox(id){ P().blocks=P().blocks.filter(b=>b.id!==id); sel=null; LOC.clear(); renderSlide(); renderInsp(); save(); }
function dupBox(id){ const b=boxById(id); if(!b) return;
  const c=JSON.parse(JSON.stringify(b)); c.id=uid("B"); c.x=(b.x||0)+3; c.y=(b.y||0)+3; c.auto=false;
  P().blocks.push(c); sel=c.id; LOC.clear(); renderSlide(); renderInsp(); save(); }

/* ---------- 保存 / 编译 ---------- */
let saveT=null;
function scheduleSave(){ if(saveFrozen) return; clearTimeout(saveT); saveT=setTimeout(save,500); }
async function save(){
  if(saveFrozen) return;
  const r=await fetch("/api/deck",{method:"POST",headers:{"content-type":"application/json"},
    body:JSON.stringify({deck:deck, rev:deckRev})});
  if(r.status===409){
    saveFrozen=true;
    const j=await r.json().catch(()=>({}));
    toast("这个页面已经过期："+(j.error||"文件被别的窗口改过")+"。请刷新页面后继续，否则会覆盖别人的改动。",true);
    $("stat").textContent="已暂停保存 · 页面过期"; $("stat").className="badge bad";
    return;
  }
  const j=await r.json().catch(()=>({}));
  if(j&&j.rev) deckRev=j.rev;
}
async function saveNow(){
  clearTimeout(saveT); saveT=null;
  await save();
  toast("已保存 "+hhmmss()+"　（deck.json + 大纲.md）");
}
async function build(){
  const st=$("stat"); st.textContent="编译中…"; st.className="badge";
  await save();
  const r=await (await fetch("/api/build",{method:"POST"})).json();
  if(r.ok){
    deck.meta=deck.meta||{}; deck.meta.fits=r.fits||{};
    if(r.rev) deckRev=r.rev;
    stamp=Date.now(); warnList=r.warnings||[];
    handEdited=!!r.handEdited;
    st.textContent="已编译 "+r.seconds+"s · "+r.pageCount+" 页"+(warnList.length?" · "+warnList.length+" 条提醒":"");
    st.className="badge "+(warnList.length?"":"ok");
    pdfInfo={exists:true,mtime:stamp,time:hhmm(),pages:r.pageCount,stale:false};
    applyPdf(pdfInfo);
    $("hand").style.display = handEdited ? "inline-block" : "none";
    $("btnRevert").style.display = handEdited ? "inline-block" : "none";
    LOC.clear();
    renderSlide(); renderInsp();
  }else{
    st.textContent="编译失败"; st.className="badge bad";
    openDrawer("编译日志","失败");
    $("src").textContent=r.log||"未知错误";
  }
}
$("pdfLink").onclick=async e=>{
  e.preventDefault();
  const url=e.currentTarget.href;
  try{
    const r=await fetch("/out/deck.pdf",{method:"HEAD",cache:"no-store"});
    if(!r.ok) throw new Error("HTTP "+r.status);
    window.open(url,"_blank");
  }catch(err){
    applyPdf({exists:false});
    toast("待编译目录 out/ 里没有 deck.pdf，先点「生成 PDF」",true);
  }
};
$("btnBuild").onclick=build;
$("zoom").oninput=e=>{ zoom=+e.target.value; renderSlide(); };
window.addEventListener("resize",()=>{ fitZoom(); renderSlide(); });
$("btnGhost").onclick=e=>{ ghost=!ghost; e.target.classList.toggle("pri",ghost); renderSlide(); };
$("btnSrc").onclick=async()=>{
  const dr=$("drawer"); dr.classList.toggle("open");
  if(!dr.classList.contains("open")) return;
  const r=await (await fetch("/api/tex",{method:"POST",headers:{"content-type":"application/json"},
    body:JSON.stringify(deck)})).json();
  openDrawer("deck.tex","预览 · "+(r.tex||"").split("\n").length+" 行");
  renderSrc(r.tex||"", 0, 0);
};
$("btnSrcClose").onclick=()=>$("drawer").classList.remove("open");
$("btnRevert").onclick=async()=>{
  const st=$("stat"); st.textContent="重新生成中…"; st.className="badge";
  const r=await (await fetch("/api/revert",{method:"POST"})).json();
  if(r.ok){
    handEdited=false; $("hand").style.display="none"; $("btnRevert").style.display="none";
    st.textContent="已按 deck.json 重新生成"; st.className="badge ok";
    stamp=Date.now(); await reload(pi);
    toast("已丢弃手改，deck.tex 回到由 deck.json 生成");
  }else{
    st.textContent="恢复失败"; st.className="badge bad";
    toast("恢复失败："+(r.error||""), true);
  }
};
fetch("/api/meta").then(r=>r.json()).then(m=>{
  const nm=(m.project||"").split(/[\\/]/).pop();
  $("proj").textContent=nm+(m.pid?(" · pid "+m.pid):"");
  $("proj").title="服务进程 PID "+(m.pid||"?")+"\n如果这个 PID 不是你双击 启动工作台.bat 起的那个，拉起 IDE 会失败。";
});
load();
})();
