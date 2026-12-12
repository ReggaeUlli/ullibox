// Upload page served in Wi-Fi mode. Kept as one small self-contained page.
#pragma once

static const char WEB_PAGE[] PROGMEM = R"HTML(<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Ullibox</title>
<style>
body{font-family:system-ui,sans-serif;margin:0;background:#fdf6e3;color:#333}
header{background:#f2b632;padding:12px 16px}h1{margin:0;font-size:1.4em}
main{padding:12px 16px;max-width:760px}
.card{background:#fff;border-radius:10px;padding:12px;margin:12px 0;box-shadow:0 1px 3px #0002}
.card h2{font-size:1.1em;margin:0 0 4px}.uid{color:#888;font-size:.8em}
.new{border:2px solid #8e6cc9}
ul{padding-left:18px;margin:6px 0}li{margin:2px 0}
button{border:0;border-radius:6px;padding:6px 10px;background:#3c8dd6;color:#fff;cursor:pointer}
button.del{background:#e05a47;padding:2px 8px;margin-left:6px}
input[type=text]{padding:5px;border:1px solid #ccc;border-radius:6px}
.bar{height:6px;background:#eee;border-radius:3px;margin-top:6px}.bar div{height:6px;background:#5bb36a;border-radius:3px;width:0}
small{color:#666}
</style></head><body>
<header><h1>Ullibox</h1><small id="status">…</small></header>
<main>
<p>Put a new card into the box once – it shows up here (purple). Then upload the audio files for it
(mp3, m4a, aac, wav, flac, ogg, opus). Files play in alphabetical order.</p>
<div id="cards"></div>
</main>
<script>
const $=s=>document.querySelector(s);
const esc=s=>s.replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const mb=b=>(b/1048576).toFixed(1)+' MB';
async function load(){
 const st=await (await fetch('/api/status')).json();
 $('#status').textContent=`Battery ${(st.battery_mv/1000).toFixed(2)} V · ${mb(st.free)} free of ${mb(st.total)}`;
 const cards=await (await fetch('/api/list')).json();
 $('#cards').innerHTML=cards.map((c,i)=>`
 <div class="card ${c.dir.endsWith(st.last_card)?'new':''}">
  <h2>${esc(c.name||'(no name)')}</h2><div class="uid">${esc(c.dir)}</div>
  <ul>${c.files.map(f=>`<li>${esc(f.n)} <small>${mb(f.s)}</small>
   <button class="del" onclick="del('${encodeURIComponent(c.dir+'/'+f.n)}')">✕</button></li>`).join('')||'<li><small>no files yet</small></li>'}</ul>
  <input type="text" id="n${i}" value="${esc(c.name||'')}" placeholder="name, e.g. Benjamin Blümchen">
  <button onclick="rename(${i},'${encodeURIComponent(c.dir)}')">Save name</button>
  <p><input type="file" id="f${i}" multiple accept="audio/*,.mp3,.m4a,.aac,.wav,.flac,.ogg,.opus">
  <button onclick="up(${i},'${encodeURIComponent(c.dir)}')">Upload</button></p>
  <div class="bar"><div id="b${i}"></div></div>
 </div>`).join('')||'<p>No cards yet.</p>';
}
async function del(p){ if(confirm('Delete '+decodeURIComponent(p)+'?')){await fetch('/api/delete?path='+p,{method:'POST'});load();} }
async function rename(i,d){ await fetch('/api/name?dir='+d+'&name='+encodeURIComponent($('#n'+i).value),{method:'POST'});load(); }
function up(i,d){
 const files=[...$('#f'+i).files]; if(!files.length) return;
 const total=files.reduce((a,f)=>a+f.size,0); let done=0;
 const next=()=>{ const f=files.shift(); if(!f){load();return;}
  const fd=new FormData(); fd.append('file',f,f.name);
  const x=new XMLHttpRequest(); x.open('POST','/api/upload?dir='+d);
  x.upload.onprogress=e=>{$('#b'+i).style.width=((done+e.loaded)/total*100)+'%'};
  x.onload=()=>{done+=f.size;next()}; x.onerror=()=>alert('Upload failed: '+f.name); x.send(fd); };
 next();
}
load();
</script></body></html>)HTML";
