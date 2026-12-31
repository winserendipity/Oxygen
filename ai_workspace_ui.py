"""Run: python ai_workspace_ui.py  (keep ai_workspace.py in the same folder)"""
import base64, mimetypes, html, json, re, shutil, sqlite3, threading, time, webbrowser
from pathlib import Path
import psutil
import webview
import local_models
import access
from ai_workspace import Browser, ROOT

PAGE = r"""<!doctype html><meta charset="utf-8"><style>
*{box-sizing:border-box;font:14px/1.55 system-ui,sans-serif;color:#eee}
body{margin:0;height:100vh;display:flex;background:radial-gradient(40% 35% at 30% 35%,#5fb2f238,transparent 70%),radial-gradient(35% 30% at 72% 65%,#c48cff30,transparent 70%),#08080a}
aside{width:240px;padding:12px;overflow:auto;border-right:1px solid #fff1}
main{flex:1;display:flex;flex-direction:column;min-width:0;padding:16px}
button{background:#fff1;border:1px solid #fff2;border-radius:99px;padding:6px 14px;cursor:pointer}
button:focus-visible{outline:2px solid #8cc8ff}
.row{display:flex;gap:6px;margin-top:6px}.row .t{flex:1;text-align:left;overflow:hidden;white-space:nowrap;text-overflow:ellipsis}
.on{background:#fff3}
#log{flex:1;overflow:auto;width:100%;max-width:760px;margin:auto}
.m{white-space:pre-wrap;overflow-wrap:anywhere;margin:14px 0}.You{margin-left:auto;width:fit-content;max-width:80%;background:#fff1;padding:10px 14px;border-radius:18px}
#box{width:100%;max-width:760px;margin:12px auto 0;padding:14px;border-radius:26px;background:#ffffff12;border:1px solid #ffffff2a;backdrop-filter:blur(24px) saturate(160%);box-shadow:inset 0 1px #fff3,0 20px 50px #0008}
textarea{width:100%;background:none;border:0;outline:0;resize:none;height:64px}
.bar{display:flex;gap:8px;align-items:center;flex-wrap:wrap}
#go{width:40px;height:40px;padding:0;background:#fff;color:#000;font-size:18px}
#go.ready{animation:b 2.4s ease-in-out infinite}@keyframes b{50%{box-shadow:0 0 0 7px #ffffff22}}
@media(prefers-reduced-motion:reduce){#go.ready{animation:none}}
:root{color-scheme:dark}
::-webkit-scrollbar{width:8px;height:8px}::-webkit-scrollbar-track{background:transparent}
::-webkit-scrollbar-thumb{background:#ffffff26;border-radius:99px}::-webkit-scrollbar-thumb:hover{background:#8cc8ff80}
.AI.rich{white-space:normal}.rich *{font-size:15px;line-height:1.7}.rich h3,.rich h3 *{font-size:19px;margin:20px 0 8px}
.rich li{margin:10px 0}.rich strong{font-weight:700}.rich strong *{font-weight:inherit}
.rich a,.rich a *{color:#8ab4f8}.rich code,.rich pre{font-family:Consolas,monospace;background:#ffffff14;border-radius:6px;padding:2px 6px}
.rich pre{overflow:auto;padding:12px}.rich pre code{background:none;padding:0}.rich td,.rich th{border:1px solid #fff2;padding:6px 10px}
.m.new{animation:rise .35s ease-out both}.new .step{animation:rise .25s ease-out both}
@keyframes rise{from{opacity:0;transform:translateY(10px);filter:blur(4px)}}
.dots i{display:inline-block;width:6px;height:6px;margin-right:4px;border-radius:9px;background:#8cc8ff;animation:dot 1s infinite alternate}
.dots i:nth-child(2){animation-delay:.2s}.dots i:nth-child(3){animation-delay:.4s}@keyframes dot{to{opacity:.2;transform:translateY(-4px)}}
.shim{height:12px;margin:14px 0;border-radius:9px;background:linear-gradient(90deg,#ffffff0a,#8cc8ff30,#ffffff0a) 0 0/200% 100%;animation:shim 1.4s linear infinite}
@keyframes shim{to{background-position:-200% 0}}
#box.sent{animation:glow .9s ease-out}@keyframes glow{30%{border-color:#8cc8ff;box-shadow:0 0 28px #5fb2f270}}
#add{width:36px;height:36px;padding:0;display:grid;place-items:center}#add svg{display:block}.copy{display:block;margin-top:10px;font-size:12px}
#menu{position:fixed;z-index:9;background:#1c1d22;border:1px solid #fff2;border-radius:14px;padding:6px;box-shadow:0 12px 30px #000a;animation:rise .15s}
#menu button{display:block;width:100%;text-align:left;background:none;border:0}#menu button:hover{background:#fff1}
@media(prefers-reduced-motion:reduce){*{animation:none!important;scroll-behavior:auto!important}}
#log{scroll-behavior:smooth}
.rich mark,.rich mark *{background:#1d3f94;color:#fff;font-weight:600}.rich mark{padding:2px 0;box-decoration-break:clone;-webkit-box-decoration-break:clone}.rich mark a{color:#a8c7fa}
#log,#box{max-width:min(1500px,100%)}main,#log{min-height:0}aside{width:clamp(180px,22vw,280px);flex:none}
.code{margin:14px 0;border-radius:16px;overflow:hidden;background:#2a2d35}
.rich .code pre{margin:0;background:none;border-radius:0;white-space:pre;tab-size:4}.rich .code pre *{font-family:Consolas,monospace;font-size:14px}
.code div{display:flex;justify-content:space-between;align-items:center;padding:8px 14px;background:#33363f;border-top:2px solid #08080a}
.rich .code pre .k{color:#c58af9}.rich .code pre .s{color:#81c995}.rich .code pre .f{color:#fca15f}.rich .code pre .n{color:#fcad70}.rich .code pre .c{color:#9aa0a6}
#notice{white-space:pre-line;max-width:560px;margin:12vh auto;padding:18px 22px;border-radius:20px;background:#ffffff0d;border:1px solid #ffffff24;text-align:center}
#menu{max-height:60vh;overflow:auto;max-width:340px}
#settings{position:fixed;inset:0;z-index:8;display:grid;place-items:center;background:#000a}
#settings>div{max-height:92vh;overflow:auto;width:min(440px,92vw);padding:22px;border-radius:24px;background:#17181d;border:1px solid #ffffff2a}
#settings label{display:block;margin:14px 0}#settings input{width:100%;margin-top:6px;accent-color:#8cc8ff}
#settings input:not([type=range]){background:#fff1;border:1px solid #fff2;border-radius:10px;padding:8px}
.thumbs{display:flex;flex-wrap:wrap;gap:8px}#log>.thumbs{justify-content:flex-end;margin-top:14px}
.thumb{position:relative;border-radius:18px;overflow:hidden;background:#fff1}.thumb img{display:block;max-width:min(320px,70vw);max-height:240px}
#files .thumb{margin-bottom:8px;border-radius:12px}#files img{width:64px;height:64px;object-fit:cover}.thumb span{display:block;padding:12px 34px 12px 14px}
.thumb button{position:absolute;top:4px;right:4px;padding:0;width:22px;height:22px;background:#000b;line-height:1}
.rich .cards{counter-reset:source;margin:14px 0}
.rich figure{margin:0;border-bottom:1px solid #ffffff14}.rich figure:last-child{border:0}
.rich figure a{display:grid;grid-template-columns:104px 1fr;grid-template-rows:auto auto;column-gap:14px;align-content:center;min-height:108px;padding:12px 6px;border-radius:14px;text-decoration:none}
.rich figure a:hover{background:#ffffff0a}
.rich figure img{grid-row:1/3;width:104px;height:82px;object-fit:cover;border-radius:14px;align-self:center}
.rich figure b{grid-column:2;grid-row:1;align-self:end;color:#eee;font-weight:600;text-decoration:underline dotted #ffffff60;text-underline-offset:5px;counter-increment:source}
.rich figure b::before{content:counter(source) ". "}
.rich figure span{grid-column:2;grid-row:2;justify-self:start;align-self:start;margin-top:8px;padding:1px 10px;border-radius:8px;font-size:12px;color:#8cc8ff;background:#8cc8ff1f}
.rich figure.extra a{display:block;min-height:0}.rich figure.extra b,.rich figure.extra span,.rich figure.extra small{display:block}
.rich figure.extra small{margin-top:4px;color:#bbb;font-size:13px;line-height:1.5;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.rich figure.extra span{display:inline-block;margin-top:8px}
.rich img.made{max-width:min(100%,520px);border-radius:16px;margin:8px 0}
.copy.mine{margin:4px 0 0 auto}
.file{display:flex;align-items:center;justify-content:space-between;gap:20px;width:min(320px,100%);margin:12px 0;padding:16px 18px;border-radius:18px;background:#ffffff12;border:1px solid #ffffff1f;cursor:pointer}
.file b,.file span{display:block;overflow-wrap:anywhere}.file span{font-size:12px;color:#aaa;margin-top:4px}
.file .get{flex:none;width:38px;height:38px;padding:0;font-size:20px}
.danger{background:#b3261e;border-color:#ff8a80}#settings h3{font-size:18px}
.checks{max-height:40vh;overflow:auto;margin:10px 0}#settings .checks label{display:flex;gap:10px;align-items:center;margin:0;padding:6px 4px;overflow-wrap:anywhere}
#settings .checks label[hidden]{display:none}#settings .checks input{width:auto;margin:0;flex:none}#shared .thumb{margin-bottom:8px;border-radius:12px}
#gear{margin-left:auto}
</style>
<aside><button onclick="pick(null)">+ New chat</button><div id="list"></div></aside>
<main><div id="log"></div>
<div id="box"><textarea id="q" aria-label="Message"></textarea><div id="shared"></div><div id="files"></div>
<div class="bar"><button id="add" aria-label="Add images or files" title="Add"><svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><path d="M8 2v12M2 8h12" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></svg></button><span id="chips"></span>
<button id="model" hidden>Google AI Mode ▾</button><button id="folder" class="on" hidden></button><button id="gear" aria-label="Settings" title="Settings">⚙</button><button id="stop" hidden>■ Stop</button><button id="go" aria-label="Send">↑</button></div></div></main>
<script>
let cur=null,busy=false,mode="",shown=false;
const $=i=>document.getElementById(i), api=()=>pywebview.api;
function el(tag,text,cls){const e=document.createElement(tag);e.textContent=text;e.className=cls||"";return e}
async function list(){const rows=await api().chats();$("list").replaceChildren(...rows.map(([id,title])=>{
 const r=el("div","","row"),t=el("button",title,"t"+(id==cur?" on":"")),x=el("button","×");
 x.title="Delete chat";t.onclick=()=>pick(id);
 x.onclick=async()=>{if(x.textContent=="×"){x.textContent="Delete?";return}
  const err=await api().delete(id);if(err)return alert(err);if(cur==id)pick(null);else list()};
 r.append(t,x);return r}))}
function bubble(role,text,files){const one=role=="You"&&text.match(/^\[Shared file: (.+)\]$/);
 if(one){const t=thumbs([{name:one[1],url:""}]);$("log").append(t);return t}
 if(files&&files.length)$("log").append(thumbs(files));const e=el("div",text,"m "+role);
 if(role=="AI"&&text[0]=="\u0001"){e.innerHTML=text.slice(1);e.classList.add("rich")}
 if(role=="AI"){let echoed=false;const junk=/^(Looking|Show all|All items removed from context|You sent:.*|AI can make mistakes.*|AI Mode (reply for|conversation:)[\s\S]*|AI Mode is (thinking|working|searching|generating).*|AI Mode response is ready|Skip to previous prompt)$/i;
  if(e.classList.contains("rich")){e.querySelectorAll("h3,p,a").forEach(n=>{const t=n.textContent.trim();if(junk.test(t)){if(/^AI Mode (reply for|conversation:)/i.test(t))echoed=true;n.remove()}});
   e.querySelectorAll("p").forEach(n=>{const m=n.textContent.trim().match(/^OXYGEN_READ[ :]+(.+)$/);if(m)n.textContent="Asked to read: "+m[1]});
   if(echoed)e.prepend(el("h3","AI Mode Conversation"));tidy(e);codeBlocks(e);e.querySelectorAll("figure img").forEach(i=>i.onerror=()=>i.remove());}
  else e.textContent=text.split("\n").filter(l=>!junk.test(l.trim())).join("\n")}
 if(role=="AI"){const c=el("button","Copy answer","copy");c.onclick=()=>{const t=e.innerText.replace(/^(Copy answer|Copy code|Use code with caution\.)$\n?/gm,"").trim();copy(t);c.textContent="Copied";setTimeout(()=>c.textContent="Copy answer",1500)};e.append(c)}
 $("log").append(e);
 if(role=="You"){const c=el("button","Copy text","copy mine");c.onclick=()=>{copy(text);c.textContent="Copied";setTimeout(()=>c.textContent="Copy text",1500)};$("log").append(c)}
 $("log").scrollTop=1e9;return e}
function tidy(root){
 const clean=n=>n.textContent.replace(/[\s\u00a0\u200b-\u200f\u2060\ufeff]/g,""),
  block=n=>!!n&&/^(P|UL|OL|LI|H3|PRE|TABLE|DIV|BR)$/.test(n.nodeName);
 const walker=root.ownerDocument.createTreeWalker(root,4),texts=[];
 while(walker.nextNode())texts.push(walker.currentNode);
 for(const t of texts){
  if(!root.contains(t)||t.parentElement.closest("pre,code"))continue;
  const mark=clean(t),lone=/^[.,;:!?·•|\-–—]+$/.test(mark),lead=t.textContent.match(/^\s*([.,;:!?])\s+(?=\S)/);
  if(!lone&&!lead)continue;
  let node=t;
  if(lone)while(node.parentNode!==root&&clean(node.parentNode)===mark)node=node.parentNode;
  let cur=node,prev=null,broken=block(node)&&lone;
  while(cur!==root&&!prev){let x=cur.previousSibling;
   while(x&&!clean(x)){if(block(x))broken=true;x=x.previousSibling}
   prev=x;if(!prev&&block(cur))broken=true;cur=cur.parentNode}
  if(!broken&&!block(prev))continue;
  const punct=lone?mark:lead[1],before=prev?clean(prev):"";
  const keep=/^[.,;:!?]+$/.test(punct)&&before.length>=15&&!/[.,;:!?]$/.test(before)&&!/^(UL|OL|PRE|TABLE|H3)$/.test(prev.nodeName);
  if(keep){if(block(prev)&&prev.nodeName!="BR"){const last=prev.lastChild;if(last.nodeType==3)last.textContent=last.textContent.trimEnd();prev.append(punct)}
   else prev.after(punct)}
  if(lone)node.remove();else t.textContent=t.textContent.slice(lead[0].length)}}
function paint(pre){const src=pre.textContent,c=/^\s*(\/\/|const |let |function )|[;{]\s*$/m.test(src);
 const re=new RegExp("("+(c?"\\/\\/.*|\\/\\*[\\s\\S]*?\\*\\/":"#.*")+")|"+
 /("{3}[\s\S]*?"{3}|'{3}[\s\S]*?'{3}|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'|`(?:\\.|[^`\\])*`)|((?<=\b(?:def|function|class) )\w+)|\b(def|class|return|if|elif|else|for|while|break|continue|import|from|as|with|try|except|finally|raise|in|not|and|or|is|lambda|pass|yield|async|await|function|const|let|var|new|public|private|static|void|True|False|None|true|false|null)\b|\b(\d+(?:\.\d+)?)\b/.source,"g");
 const parts=[];let at=0;for(const m of src.matchAll(re)){parts.push(src.slice(at,m.index),el("span",m[0],m[1]?"c":m[2]?"s":m[3]?"f":m[4]?"k":"n"));at=m.index+m[0].length}
 pre.replaceChildren(...parts,src.slice(at))}
function codeBlocks(e){e.querySelectorAll("p").forEach(p=>{if(/^(Use code with caution\.?|Copy code)$/i.test(p.textContent.trim()))p.remove()});
 e.querySelectorAll("pre").forEach(pre=>{const src=pre.textContent.replace(/\n$/,""),box=el("div","","code"),foot=el("div",""),b=el("button","Copy code");
  b.onclick=()=>{copy(src);b.textContent="Copied";setTimeout(()=>b.textContent="Copy code",1500)};
  pre.replaceWith(box);pre.textContent=src;paint(pre);foot.append(el("span","Use code with caution."),b);box.append(pre,foot)})}
function notice(){const n=el("div","Oxygen uses Google\u2019s Hydrogen AI model.\n\nNo Google account sign-in required, but you are not anonymous. Google still receives your messages, images, IP address, device details and cookies, and may keep them.\n\nYour chats are also saved on this computer. Don\u2019t share passwords or private details.");n.id="notice";$("log").append(n)}
addEventListener("resize",()=>document.querySelectorAll("#log .m").forEach(m=>m.style.minHeight=""));
function copy(text){const t=el("textarea",text);document.body.append(t);t.select();document.execCommand("copy");t.remove()}
function toTop(q,a){a.style.minHeight=Math.max(0,$("log").clientHeight-q.offsetHeight-40)+"px";q.scrollIntoView({block:"start"})}
function closeMenu(){$("menu")?.remove()}
document.addEventListener("click",closeMenu);document.addEventListener("scroll",e=>{if(e.target.id!="menu")closeMenu()},true);
document.addEventListener("keydown",e=>{if(e.key=="Escape")closeMenu()});
document.addEventListener("contextmenu",e=>{closeMenu();const a=e.target.closest("#log a");if(!a)return;e.preventDefault();
 const m=el("div","");m.id="menu";
 for(const [name,run] of [["Copy link",()=>copy(a.href)],["Copy text",()=>copy(a.innerText)],["Open link",()=>api().open(a.href)]]){
  const b=el("button",name);b.onclick=run;m.append(b)}
 document.body.append(m);m.style.left=Math.min(e.clientX,innerWidth-m.offsetWidth-8)+"px";m.style.top=Math.min(e.clientY,innerHeight-m.offsetHeight-8)+"px"});
async function pick(id){cur=id;$("log").replaceChildren();if(id)(await api().messages(id)).forEach(m=>bubble(...m));
 if(!$("log").children.length)notice();list()}
let pending=[],creating=false;
function thumbs(files,remove){const row=el("div","","thumbs");files.forEach((f,i)=>{const t=el("div","","thumb");
 if(f.url){const m=el("img","");m.src=f.url;m.alt=f.name;t.append(m)}else t.append(el("span","\ud83d\udcc4 "+f.name));
 if(remove){const x=el("button","\u00d7");x.setAttribute("aria-label","Remove "+f.name);x.onclick=async()=>show(await api().remove(i));t.append(x)}row.append(t)});return row}
function show(files){pending=files;$("files").replaceChildren(thumbs(files,true))}
function setCreate(on){creating=on}
async function send(read){read=typeof read=="string"?read:null;const text=read?"[Shared file: "+read+"]":$("q").value.trim()||(shared.length?"Please check these files.":"");if(!text||busy)return;busy=true;
 const from=cur;$("notice")?.remove();const q=bubble("You",text,read?[]:pending.concat(shared.map(n=>({name:n.split("/").pop(),url:""}))));if(!read){shared=[];$("shared").replaceChildren()};pending=[];$("files").replaceChildren(),w=bubble("AI","");q.classList.add("new");
 const dots=el("div","","dots");dots.append(el("i",""),el("i",""),el("i",""));
 w.replaceChildren(dots,...[90,75,55].map(n=>{const l=el("div","","shim");l.style.width=n+"%";return l}));toTop(q,w);
 $("box").classList.add("sent");setTimeout(()=>$("box").classList.remove("sent"),900);$("q").value="";$("go").classList.remove("ready");
 if(model){$("stop").hidden=false;$("go").hidden=true}
 let waiting=true;(async()=>{while(waiting){await new Promise(d=>setTimeout(d,300));
  const part=await api().progress();if(waiting&&part&&cur==from&&w.isConnected){w.textContent=part;w.style.minHeight=""}}})();
 const r=await api().send(from,read?"":mode+text,model,creating,read);busy=false;waiting=false;$("stop").hidden=true;$("go").hidden=false;setCreate(false);
 if(r.error)alert(r.error);if(cur!=from)return list();await pick(r.chat);
 if(r.stopped){$("q").value=text;bubble("AI","Stopped. Your prompt is back in the box.");return}
 const ai=[...document.querySelectorAll("#log .AI")].pop(),you=[...document.querySelectorAll("#log .You")].pop();
 if(r.wants&&r.wants.length){const name=r.wants[0];
  ask("Allow reading this file?",name+" \u2014 its text will be sent to "+(model?model.name+" on your computer.":"Google AI Mode."),"Allow",()=>send(name))}
 if(!r.error&&ai){ai.classList.add("new");ai.querySelectorAll("p,h3,li,pre,table,.copy").forEach((b,i)=>{b.classList.add("step");b.style.animationDelay=Math.min(i*.02,.2)+"s"});toTop(you,ai)}}
$("go").onclick=send;$("folder").onclick=toggleAccess;
$("add").onclick=e=>{e.stopPropagation();closeMenu();const m=el("div",""),r=$("add").getBoundingClientRect();m.id="menu";
 for(const [name,run] of [["Add images",async()=>show(await api().attach("images"))],["Add files",async()=>show(await api().attach("files"))]]){
  const b=el("button",name);b.onclick=run;m.append(b)}
 document.body.append(m);m.style.left=r.left+"px";m.style.bottom=innerHeight-r.top+8+"px"};$("gear").onclick=e=>{e.stopPropagation();closeMenu();const m=el("div",""),r=$("gear").getBoundingClientRect();m.id="menu";
 for(const [name,run] of [["Enable access to a folder",pickFolder],["Self Destruct",confirmDestroy]]){
  const b=el("button",name);b.onclick=run;m.append(b)}
 document.body.append(m);m.style.left=Math.max(8,r.right-m.offsetWidth)+"px";m.style.bottom=innerHeight-r.top+8+"px"};
let folder=null;
function setFolder(f){folder=f;$("folder").hidden=!f;$("folder").textContent=f?"\ud83d\udcc2 "+f+" \u00d7":"";$("folder").title=f?"Access is on. Click to turn off.":""}
async function toggleAccess(kind){if(folder){await api().disable_access();return setFolder(null)}
 const files=kind=="files";
 ask(files?"Access specific files?":"Enable access to a folder?",(files?"You will choose the files; no others can be read.":"You will choose one folder.")+" Oxygen sends the file names with your first message in each chat. A file's text is sent only after you press Allow. With Google AI Mode this goes to Google. Nothing is changed or deleted. Access turns off when you close Oxygen.",files?"Choose files":"Choose folder",
  async()=>{const r=await api().enable_access(kind);if(r.error)alert(r.error);if(r.label)setFolder(r.label)})}
let shared=[];
function showShared(names){shared=names;const row=el("div","","thumbs");names.forEach((n,i)=>{const t=el("div","","thumb"),x=el("button","\u00d7");
 t.append(el("span","\ud83d\udcc4 "+n));x.setAttribute("aria-label","Remove "+n);x.onclick=async()=>showShared(await api().share(shared.filter((_,j)=>j!=i)));t.append(x);row.append(t)});$("shared").replaceChildren(row)}
async function pickFolder(){const r=await api().scan_folder();if(r.error)return alert(r.error);if(!r.files)return;
 if(!r.files.length)return alert("No shareable files found in that folder.");
 const o=el("div",""),p=el("div",""),list=el("div","","checks");o.id="settings";
 const find=el("input","");find.placeholder="Search files";find.setAttribute("aria-label","Search files");
 const rows=r.files.map(n=>{const l=el("label",""),c=el("input","");c.type="checkbox";c.value=n;c.checked=shared.includes(n);l.append(c,el("span",n));list.append(l);return l});
 const go=el("button",""),no=el("button","Cancel"),ticked=()=>rows.map(l=>l.firstChild).filter(c=>c.checked).map(c=>c.value);
 const count=()=>{const n=ticked().length;go.textContent="Submit "+n+" file(s)";go.disabled=!n};list.onchange=count;count();
 find.oninput=()=>rows.forEach(l=>l.hidden=!l.textContent.toLowerCase().includes(find.value.toLowerCase()));
 go.onclick=async()=>{showShared(await api().share(ticked()));o.remove();$("q").focus()};no.onclick=()=>o.remove();
 p.append(el("h3","Choose files from "+r.folder),el("p","Ticked files are sent with your next message. With Google AI Mode, their text goes to Google."),find,list,no," ",go);o.append(p);document.body.append(o)}
function ask(title,text,ok,run){const o=el("div",""),p=el("div","");o.id="settings";const no=el("button","Cancel"),yes=el("button",ok);
 no.onclick=()=>o.remove();yes.onclick=()=>{o.remove();run()};p.append(el("h3",title),el("p",text),no," ",yes);o.append(p);document.body.append(o);no.focus()}
function confirmDestroy(){if($("settings"))return;const o=el("div",""),p=el("div","");o.id="settings";
 const no=el("button","Cancel"),yes=el("button","Self Destruct","danger");
 p.append(el("h3","Self Destruct?"),el("p","This permanently deletes everything in your ai_workspace folder: all conversations, attached images and files, settings, your Unsloth API key and the browser data. Oxygen then closes. This cannot be undone."),
  el("p","Copies you saved elsewhere, your local AI models and anything Google already received are not deleted."),no," ",yes);
 no.onclick=()=>o.remove();
 yes.onclick=async()=>{yes.disabled=no.disabled=true;yes.textContent="Deleting\u2026";const err=await api().self_destruct();if(err){alert(err);api().quit()}};
 o.append(p);document.body.append(o);no.focus()}
$("stop").onclick=()=>api().stop();
let model=null;const sizes=[4,8,16,32,64,128,256];
function use(m){model=m;$("model").textContent=(m?m.name:"Google AI Mode")+" \u25be"}
$("model").onclick=async e=>{e.stopPropagation();closeMenu();const box=$("model").getBoundingClientRect();
 const m=el("div","Looking for local models\u2026");m.id="menu";document.body.append(m);
 const place=()=>{m.style.left=Math.max(8,Math.min(box.left,innerWidth-m.offsetWidth-8))+"px";m.style.bottom=innerHeight-box.top+8+"px"};place();
 const found=await api().models();m.textContent="";
 const add=(name,run)=>{const b=el("button",name);b.onclick=run;m.append(b)};
 add("Google AI Mode",()=>use(null));found.forEach(x=>add(x.src+": "+x.name,()=>use(x)));
 if(!found.length)m.append(el("div","No local models found"));add("Local model settings",openSettings);place()};
async function openSettings(){const c=await api().get_settings(),o=el("div",""),p=el("div","");o.id="settings";
 const field=(text,value,type)=>{const l=el("label",text),i=el("input","");i.type=type||"text";i.value=value;l.append(i);p.append(l);return [l,i]};
 const [cl,ctx]=field("",0,"range");ctx.min=0;ctx.max=6;ctx.value=Math.max(0,sizes.indexOf(c.context/1024));
 const tag=el("div","");cl.prepend(tag);(ctx.oninput=()=>tag.textContent="Context length: "+sizes[ctx.value]+"K")();
 const [,dir]=field("Ollama model location",c.model_dir);
 const browse=el("button","Browse");browse.onclick=async()=>{dir.value=await api().browse()||dir.value};p.append(browse);
 cl.append(el("div","Context length determines how much of your conversation local LLMs can remember and use to generate responses."));
 const [,url]=field("Unsloth address",c.unsloth_url),[,key]=field("Unsloth API key",c.unsloth_key,"password");
 const ok=el("button","Save settings"),no=el("button","Cancel");no.onclick=()=>o.remove();
 ok.onclick=async()=>{await api().save_settings({context:sizes[ctx.value]*1024,model_dir:dir.value,unsloth_url:url.value,unsloth_key:key.value.trim()});o.remove();alert(await api().check_unsloth())};
 const paste=el("button","Paste key"),see=el("button","Show key");
 paste.onclick=async()=>{const t=await api().clipboard();if(t)key.value=t;else alert("The clipboard is empty or could not be read. Try Ctrl+V.")};
 see.onclick=()=>{const hide=key.type=="text";key.type=hide?"password":"text";see.textContent=hide?"Show key":"Hide key"};
 p.append(paste," ",see,el("div"," "),ok," ",no);o.append(p);document.body.append(o)}
$("log").onclick=e=>{const f=e.target.closest(".file");
 if(f){const {chat,name}=f.dataset;return e.target.closest(".get")?api().save_file(chat,name):api().open_file(chat,name)}
 const a=e.target.closest("a");if(a){e.preventDefault();api().open(a.href)}};
$("q").oninput=()=>$("go").classList.toggle("ready",!!$("q").value.trim());
$("q").onkeydown=e=>{if(e.key=="Enter"&&!e.shiftKey&&!e.isComposing){e.preventDefault();send()}};
if($("win"))$("win").onclick=()=>{shown=!shown;api().show(shown);$("win").textContent=shown?"Hide browser":"Show browser"};
for(const [name,prefix] of [["Research","Research this and cite sources: "],["Compare","Compare these: "],["Explain","Explain simply: "]]){
 const b=el("button",name);b.onclick=()=>{const on=mode!=prefix;mode=on?prefix:"";[...$("chips").children].forEach(c=>c.classList.remove("on"));b.classList.toggle("on",on)};$("chips").append(b," ")}
const hints=["Ask anything…","Compare two laptops…","What is in this image?"];let h=0,n=0;
setInterval(()=>{$("q").placeholder=hints[h].slice(0,++n);if(n>hints[h].length+20){n=0;h=(h+1)%hints.length}},80);
addEventListener("pywebviewready",()=>pick(null));
</script>"""


def preview(path):
    """Name for the chat, plus picture data when the file is an image."""
    p, kind = Path(path), mimetypes.guess_type(path)[0] or ""
    name, url = re.sub(r"^\d{16,}_", "", p.name), ""
    if kind.startswith("image/") and p.is_file() and p.stat().st_size < 15_000_000:
        url = f"data:{kind};base64,{base64.b64encode(p.read_bytes()).decode()}"
    return {"name": name, "url": url}


class Api:
    def __init__(self):
        self._db = sqlite3.connect(ROOT / "workspace.db", check_same_thread=False)
        self._db.executescript("""
            CREATE TABLE IF NOT EXISTS chats(id INTEGER PRIMARY KEY, title TEXT, url TEXT);
            CREATE TABLE IF NOT EXISTS msgs(id INTEGER PRIMARY KEY, chat INT,
                role TEXT, text TEXT, files TEXT);""")
        self._lock, self._sending = threading.RLock(), threading.Lock()
        self._files, self._busy, self._window = [], None, None
        self._folder, self._told = None, set()  # computer access is off at every start
        self._scan, self._share = None, []
        self._browser = Browser()
        self._browser.start()
        self._browser.jobs.put({"warm": True})

    def _sql(self, query, *args):
        with self._lock, self._db:
            cur = self._db.execute(query, args)
            return cur.fetchall() if query.startswith("SELECT") else cur.lastrowid

    def chats(self):
        return self._sql("SELECT id,title FROM chats ORDER BY id DESC")

    def messages(self, chat):
        rows = self._sql("SELECT role,text,files FROM msgs WHERE chat=? ORDER BY id", chat)
        return [("You" if r == "You" else "AI", t, [preview(f) for f in json.loads(fs)])
                for r, t, fs in rows]

    def attach(self, kind):
        types = (("Images (*.png;*.jpg;*.jpeg;*.webp;*.gif)",) if kind == "images" else
                 ("Documents (*.pdf;*.txt;*.md;*.csv;*.docx;*.pptx;*.xlsx;*.py;*.json)", "All files (*.*)"))
        picked = self._window.create_file_dialog(webview.OPEN_DIALOG, allow_multiple=True,
                                                 file_types=types)
        self._files += list(picked or [])
        return [preview(f) for f in self._files]

    def remove(self, index):
        del self._files[index]
        return [preview(f) for f in self._files]

    def open(self, url):
        if url.startswith(("http://", "https://")):
            webbrowser.open(url)

    def models(self):
        return local_models.models()

    def stop(self):
        local_models.stop()

    def check_unsloth(self):
        return local_models.check_unsloth()

    def clipboard(self):
        return local_models.clipboard()

    def get_settings(self):
        return local_models.settings()

    def save_settings(self, new):
        local_models.save(new)

    def browse(self):
        picked = self._window.create_file_dialog(webview.FOLDER_DIALOG)
        return picked[0] if picked else ""

    def _file(self, chat, name):
        return ROOT / "attachments" / str(int(chat)) / Path(name).name

    def open_file(self, chat, name):
        path = self._file(chat, name)
        # Only everyday document types are opened directly.
        if path.is_file() and path.suffix.lower() in (".pdf", ".docx", ".xlsx", ".pptx", ".txt", ".md",
                                                      ".csv", ".png", ".jpg", ".jpeg"):
            webbrowser.open(path.as_uri())

    def save_file(self, chat, name):
        path = self._file(chat, name)
        if path.is_file():
            target = self._window.create_file_dialog(webview.SAVE_DIALOG, save_filename=path.name)
            if target:
                shutil.copy2(path, target if isinstance(target, str) else target[0])

    def self_destruct(self):
        """Deletes the whole data folder, then closes. Returns a message if anything is left."""
        models = Path(local_models.settings()["model_dir"]).resolve()
        keep = models.is_relative_to(ROOT.resolve())
        local_models.stop()
        # The hidden browser locks its files, so end it first.
        profile = str(ROOT / "browser_profile")
        running = []
        for proc in psutil.process_iter(["cmdline"]):
            try:
                if profile in " ".join(proc.info["cmdline"] or []):
                    proc.kill()
                    running.append(proc)
            except psutil.Error:
                pass
        psutil.wait_procs(running, timeout=5)
        with self._lock:
            self._db.close()
        for _ in range(10):
            for item in ROOT.glob("*"):
                if keep and (models == item.resolve() or models.is_relative_to(item.resolve())):
                    continue
                if item.is_dir():
                    shutil.rmtree(item, ignore_errors=True)
                else:
                    try:
                        item.unlink()
                    except OSError:
                        pass
            if not any(ROOT.glob("*")):
                break
            time.sleep(0.5)
        if not keep:
            try:
                ROOT.rmdir()
            except OSError:
                return f"Some files are still in use. Delete this folder by hand: {ROOT}"
        threading.Timer(0.3, self.quit).start()

    def quit(self):
        self._window.destroy()

    def _done(self, chat, answer):
        if not self._folder:
            return {"chat": chat}
        self._told.add(chat)
        return {"chat": chat, "wants": access.requests(self._folder, answer)}

    def enable_access(self, kind="folder"):
        if kind == "files":
            chosen = self._window.create_file_dialog(webview.OPEN_DIALOG, allow_multiple=True)
            if not chosen:
                return {}
            scope = list(chosen)
            names = access.listing(scope)
            if not names:
                return {"error": "Those files cannot be shared. Password and key files are blocked."}
            label = names[0] if len(names) == 1 else f"{len(names)} files"
        else:
            chosen = self._window.create_file_dialog(webview.FOLDER_DIALOG)
            if not chosen:
                return {}
            scope = chosen[0]
            if access.too_broad(scope):
                return {"error": "Choose a specific project folder, not a drive, your user folder or Oxygen's data."}
            label = Path(scope).name
        self._folder, self._told = scope, set()
        return {"label": label}

    def scan_folder(self):
        chosen = self._window.create_file_dialog(webview.FOLDER_DIALOG)
        if not chosen:
            return {}
        if access.too_broad(chosen[0]):
            return {"error": "Choose a specific project folder, not a drive, your user folder or Oxygen's data."}
        self._scan = chosen[0]
        return {"folder": Path(chosen[0]).name, "files": sorted(access.listing(chosen[0], 500))}

    def share(self, names):
        self._share = [n for n in names if self._scan and access.allowed(self._scan, n)]
        return self._share

    def disable_access(self):
        self._folder, self._told = None, set()

    def progress(self):
        return self._browser.partial if self._busy else ""

    def show(self, visible):
        self._browser.jobs.put({"show": visible})

    def delete(self, chat):
        if chat == self._busy:
            return "Wait for the reply before deleting this chat."
        self._sql("DELETE FROM msgs WHERE chat=?", chat)
        self._sql("DELETE FROM chats WHERE id=?", chat)
        shutil.rmtree(ROOT / "attachments" / str(chat), ignore_errors=True)
        self._browser.chat = None

    def send(self, chat, prompt, model=None, create=False, read=None):
        if not self._sending.acquire(blocking=False):
            return {"chat": chat, "error": "Still waiting for the last reply."}
        try:
            if chat is None:
                chat = self._sql("INSERT INTO chats(title) VALUES(?)", prompt[:35])
            self._busy, self._browser.partial = chat, ""
            folder = ROOT / "attachments" / str(chat)
            folder.mkdir(parents=True, exist_ok=True)
            saved = [shutil.copy2(f, folder / f"{time.time_ns()}_{Path(f).name}")
                     for f in self._files]
            saved, self._files = [str(f) for f in saved], []
            rows = self._sql("SELECT role,text FROM msgs WHERE chat=? ORDER BY id", chat)
            plain = lambda t: html.unescape(re.sub("<[^>]+>", " ", re.sub(
                r"<h3>\s*AI Mode (reply for|conversation:)[\s\S]*?</h3>", "", t, flags=re.I))).replace("\x01", "")
            url = self._sql("SELECT url FROM chats WHERE id=?", chat)[0][0]
            add = "INSERT INTO msgs(chat,role,text,files) VALUES(?,?,?,?)"
            shown, sent, saved_shared = prompt, prompt, []
            if read:
                if not self._folder:
                    return {"chat": chat, "error": "Computer access is off."}
                shown, sent = f"[Shared file: {read}]", access.contents(self._folder, read)
            elif self._share:
                sent = access.bundle(self._scan, self._share, prompt)
                saved_shared = [str(access.allowed(self._scan, n)) for n in self._share]
                self._share = []
            elif self._folder and chat not in self._told:
                sent = access.introduce(self._folder, prompt)
            self._sql(add, chat, "You", shown, json.dumps(saved + saved_shared))
            if model and create:
                return {"chat": chat, "error": "Create image works with Google AI Mode only."}
            if model:
                local_models.stopping.clear()
                answer = local_models.chat(
                    model, [(r == "You", plain(t)) for r, t in rows], sent, saved)
                self._sql(add, chat, model["name"], answer, "[]")
                return self._done(chat, answer)
            # Only earlier Google exchanges may be sent back to Google.
            history = [pair for q, a in zip(rows, rows[1:])
                       if q[0] == "You" and a[0] == "AI Mode" for pair in (q, a)]
            self._browser.jobs.put(dict(
                chat=chat, prompt=sent, files=saved, url=url, create=create,
                last_user=next((t for r, t in reversed(history) if r == "You"), ""),
                recap="\n".join(f"{r}: {plain(t)[:600]}" for r, t in history[-6:])))
            _, answer, new_url, error = self._browser.results.get()
            if error:
                return {"chat": chat, "error": error}
            self._sql(add, chat, "AI Mode", answer, "[]")
            self._sql("UPDATE chats SET url=? WHERE id=?", new_url, chat)
            return self._done(chat, answer)
        except local_models.Stopped:
            return {"chat": chat, "stopped": True}
        except Exception as e:
            return {"chat": chat, "error": str(e)}
        finally:
            self._busy = None
            self._sending.release()


if __name__ == "__main__":
    api = Api()
    api._window = webview.create_window("Oxygen", html=PAGE, js_api=api,
                                        width=1100, height=750)
    webview.start()
