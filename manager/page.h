static const char page[]=R"html(<!doctype html>
<meta charset=utf-8><meta name=viewport content="width=device-width, initial-scale=1">
<title>NNBuild | Storage</title>
<style>
body{background:#121417;color:#f5eee4;max-width:920px;margin:6vh auto;padding:16px;font:16px/1.6 system-ui}
h1,b{color:#ffb33e}button,input,select{background:#292c32;color:inherit;padding:10px;border:1px solid #52565b;border-radius:5px;margin:3px}
button{cursor:pointer}button:hover{border-color:orange}button:disabled{opacity:.4;cursor:default}
article{border-top:1px solid #444;padding:10px 0;display:flex;align-items:center;flex-wrap:wrap}
span{flex:1;overflow-wrap:anywhere;min-width:140px}strong{color:#ffb33e}progress{width:100%}
</style>
<h1>NNBUILD / STORAGE</h1>
<form><input id=pin type=password placeholder="TV PIN" maxlength=8 required><button>Connect</button></form>
<strong id=msg></strong>
<main hidden>
<select id=drive></select><button id=refresh>Refresh</button>
<p id=info></p><button id=up>↑ Parent</button><button id=folder>New folder</button>
<button id=choose>Use for game</button>
<p><input id=files type=file multiple><button id=send>Upload</button></p>
<progress hidden></progress>
<p>Copy files to <select id=target></select> in the same folder. Existing files are kept.</p>
<section></section></main>
<script>
const $=s=>document.querySelector(s), drive=$('#drive'),target=$('#target'),msg=$('#msg'),bar=$('progress')
let path='',volumes=[]
function api(op,name='',to='',file=null){
 return new Promise((ok,fail)=>{
 const x=new XMLHttpRequest()
 x.open('POST','/api?'+new URLSearchParams({op,id:drive.value,path,name,to}))
 x.setRequestHeader('X-PIN',$('#pin').value)
 if(op==='download')x.responseType='blob'
 if(file){
   x.setRequestHeader('Content-Type','application/octet-stream')
   x.upload.onprogress=e=>{bar.hidden=false;bar.max=e.total;bar.value=e.loaded}
 }
 x.onerror=()=>fail(Error('Connection lost'))
 x.onload=()=>x.status===200?ok(x.response):fail(Error(x.status===403?'Check PIN':x.response||'Failed'))
 x.send(file)
 })
}
function run(fn){return async e=>{
 e.preventDefault();msg.textContent='';$('main').inert=true
 try{await fn()}catch(err){msg.textContent=err.message}
 finally{bar.hidden=true;$('main').inert=false}
}}
function button(row,title,fn,disabled=false){
 let b=document.createElement('button');b.textContent=title;b.disabled=disabled;b.onclick=run(fn);row.append(b)
}
async function list(){
 const lines=(await api('list')).split('\n'),[rw,free,play]=lines.shift().split('\t'),ro=rw!=='1'
 $('#info').textContent='/duke3d/'+path+' · '+(free/1048576).toFixed(0)+' MiB free · '+(ro?'Read only':'Writable')
 $('#folder').disabled=$('#files').disabled=$('#send').disabled=ro
 $('#up').disabled=!path;$('#choose').disabled=play!=='1'
 target.replaceChildren(...volumes.filter(([v,w])=>v!==drive.value&&w==='1').map(([v])=>new Option(v,v)))
 const section=$('section');section.replaceChildren()
 for(const line of lines.filter(Boolean).sort()){
 const [size,n]=line.split('\t'),row=document.createElement('article'),label=document.createElement('span')
 label.textContent=n+(size==='D'?'/':' · '+(size/1048576).toFixed(2)+' MiB');row.append(label)
 if(size==='D')button(row,'Open',()=>{path+=n+'/';return list()})
 else{
 button(row,'Download',async()=>{let a=document.createElement('a');a.href=URL.createObjectURL(await api('download',n));a.download=n;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),60000)})
 button(row,'Copy',async()=>{await api('copy',n,target.value);msg.textContent='Copied '+n},!target.value)
 }
 button(row,'Rename',async()=>{let t=prompt('New name',n);if(t){await api('rename',n,t);await list()}},ro)
 button(row,'Delete',async()=>{if(confirm('Delete '+n+'?')){await api('delete',n);await list()}},ro)
 section.append(row)
 }
}
$('form').onsubmit=$('#refresh').onclick=run(async()=>{
 volumes=(await api('roots')).trimEnd().split('\n').map(l=>l.split('\t'))
 const previous=drive.value||'TV'
 drive.replaceChildren(...volumes.map(([v,w])=>new Option(v+(w==='1'?'':' (RO)'),v)))
 if(volumes.some(([v])=>v===previous))drive.value=previous
 path='';$('main').hidden=false;await list()
})
drive.onchange=run(()=>{path='';return list()})
$('#up').onclick=run(()=>{path=path.split('/').slice(0,-2).map(s=>s+'/').join('');return list()})
$('#choose').onclick=run(async()=>{await api('select');msg.textContent='Selected. Press OK on the TV to play.'})
$('#folder').onclick=run(async()=>{let n=prompt('Folder name');if(n){await api('mkdir',n);await list()}})
$('#send').onclick=run(async()=>{for(const f of $('#files').files){msg.textContent=f.name;await api('upload',f.name,'',f)}msg.textContent='Done';await list()})
</script>)html";
