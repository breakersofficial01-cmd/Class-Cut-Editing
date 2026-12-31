// Render a seekable HTML promo (window.ready, window.seek(t)) to video with parallel pages.
// node render.js <dir> <out.mp4> [workers=4]      full silent render
// node render.js <dir> <sheet_dir> --at 1,2.5,3   stills only
const {chromium}=require('playwright'),fs=require('fs'),path=require('path'),http=require('http'),{spawnSync}=require('child_process');
(async()=>{const[dir,out,a='4',ts]=process.argv.slice(2);const root=path.resolve(dir);
const srv=http.createServer((q,r)=>{const f=path.join(root,path.normalize(decodeURIComponent(q.url.split('?')[0])));if(!f.startsWith(root)||!fs.existsSync(f)){r.writeHead(404);return r.end()}
 r.writeHead(200,{'content-type':{'.html':'text/html;charset=utf-8','.jpg':'image/jpeg','.png':'image/png','.ttf':'font/ttf','.js':'text/javascript'}[path.extname(f)]||'application/octet-stream'});fs.createReadStream(f).pipe(r)}).listen(0,'127.0.0.1');
await new Promise(r=>srv.once('listening',r));const url=`http://127.0.0.1:${srv.address().port}/index.html`;
const stills=a==='--at',W=stills?1:+a;const b=await chromium.launch();let info,times;const tmp=stills?out:out+'.frames';fs.mkdirSync(tmp,{recursive:true});
await Promise.all([...Array(W)].map(async(_,w)=>{const pg=await b.newPage({viewport:{width:1080,height:1920}});pg.on('pageerror',e=>{console.error(e);process.exit(1)});await pg.goto(url);info=await pg.evaluate(()=>window.ready);
 times=stills?ts.split(',').map(Number):[...Array(Math.round(info.DUR*info.FPS))].map((_,i)=>i/info.FPS);
 for(let i=w;i<times.length;i+=W){await pg.evaluate(t=>window.seek(t),times[i]);await pg.screenshot({path:path.join(tmp,String(i).padStart(5,'0')+'.jpg'),type:'jpeg',quality:94})}}));
await b.close();srv.close();if(!stills){const r=spawnSync('ffmpeg',['-v','error','-y','-framerate',info.FPS,'-i',tmp+'/%05d.jpg','-c:v','libx264','-crf','17','-preset','fast','-pix_fmt','yuv420p',out],{stdio:'inherit'});fs.rmSync(tmp,{recursive:true});process.exitCode=r.status}
console.log('done',times.length,info)})();
