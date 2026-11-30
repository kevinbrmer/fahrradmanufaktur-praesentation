
const B=document.getElementById('buehne'),FS=[...B.querySelectorAll('.folie')],V=document.getElementById('vorschau'),list=document.getElementById('liste');
const buttons=FS.map((f,k)=>{const b=document.createElement('button');b.type='button';const t=f.querySelector('h1,h2').textContent.trim();const label=f.dataset.nav||(k===0?'Titelfolie':f.classList.contains('schluss')?'Schlussfolie':t);b.title=label;
if([2,7,11,15,19].includes(k))b.className='trenner';const nr=document.createElement('span');nr.className='nr';nr.textContent=f.querySelector('.foliennummer').textContent.replace(/^([1-9])(?=\D|$)/,'0$1');const name=document.createElement('span');name.textContent=label;b.append(nr,name);b.onclick=()=>zeige(k);list.append(b);return b});
const istBox=document.querySelector('.st-iststart'),istIndex=FS.indexOf(istBox.closest('.folie'));
const istSchritte=(()=>{const pts=[...istBox.querySelectorAll('li')],layers=[...istBox.querySelectorAll('.ist-layer')];let pos=-1;
function show(i){pos=i;istBox.toggleAttribute('data-focus',i>=0);pts.forEach((p,n)=>{if(n===i)p.setAttribute('aria-current','step');else p.removeAttribute('aria-current');layers[n].toggleAttribute('hidden',n!==i)})}
return {show,step(d){const n=pos+d;if(n< -1||n>=pts.length)return false;show(n);return true}}})();
const engpass=(()=>{const r=document.getElementById('engpasslauf'),v=r.querySelector('video');let epoch=0;function end(){++epoch;v.pause();r.dataset.state='end'}function run(){const id=++epoch;r.dataset.state='run';v.currentTime=0;v.playbackRate=2.5;v.play().catch(()=>{if(id===epoch){r.dataset.state='error';r.querySelector('[role=status]').textContent='Video nicht abspielbar. Mit ↑ zum Endstand.'}})}function leave(){++epoch;v.pause();r.querySelector('[role=status]').textContent=''}v.addEventListener('ended',()=>{if(r.dataset.state==='run')end()});return {index:FS.indexOf(r.closest('.folie')),enter(back){if(back)end();else run()},leave,step(d){if(d>0&&r.dataset.state!=='end'){end();return true}if(d<0&&r.dataset.state==='end'){run();return true}return false}}})();
const tourIndex=FS.indexOf(document.querySelector('#schicht-tour').closest('.folie'));
const dbPanels=[...document.querySelectorAll('#db-posten article')],dbLines=[...document.querySelectorAll('#schicht-db>div:first-child tbody tr')].slice(0,4).concat(document.querySelector('#schicht-db tfoot tr'));let dbIndex=0;function dbShow(i){dbIndex=i;const final=i===dbPanels.length;document.getElementById("schicht-db").toggleAttribute("data-fazit",final);const card=Math.min(i,dbPanels.length-1);dbPanels.forEach((p,n)=>{p.hidden=card!==n;dbLines[n].toggleAttribute('data-on',i===n)})}function dbStep(d){const i=dbIndex+d;if(i<0||i>dbPanels.length)return false;dbShow(i);return true}
function zeige(k,reverse=false){if(k===6)dbShow(reverse?dbPanels.length:0);if(k===engpass.index)engpass.enter(reverse);else engpass.leave();istSchritte.show(k===istIndex&&reverse?3:-1);if(k===tourIndex)schichtTour.enter(reverse);else if(FS[tourIndex].classList.contains('aktiv'))schichtTour.leave();fahrt.select(k);stapler.select(k);spray.select(k);kurs.select(k);stoppuhr.select(k);finale.select(k);FS.forEach((s,n)=>s.classList.toggle('aktiv',k===n));buttons.forEach((b,n)=>{if(n===k)b.setAttribute('aria-current','page');else b.removeAttribute('aria-current')});const row=buttons[k].getBoundingClientRect(),box=list.getBoundingClientRect();if(row.bottom>box.bottom)list.scrollTop+=row.bottom-box.bottom;else if(row.top<box.top)list.scrollTop+=row.top-box.top;}
const zoomBasis=window.devicePixelRatio||1, blatt=B.parentElement, nav=document.getElementById('portfolio');
function skaliere(){
  // Fit to a resized window, but preserve the user's subsequent native page zoom.
  const z=(window.devicePixelRatio||1)/zoomBasis,w=innerWidth*z,small=w<=600;
  document.body.classList.toggle('schmal',small);
  const navWidth=small?Math.max(116,w*.33):Math.max(236,Math.min(305,w*.21));
  document.body.style.gridTemplateColumns=`${navWidth/z}px minmax(0,1fr)`;
  nav.style.zoom=String(1/z);V.style.margin=`${Math.max(4,Math.min(24,w*.0125))/z}px`;
  const s=Math.min(V.offsetWidth/1920,V.offsetHeight/1080)*z;
  blatt.style.width=`${1920*s}px`;blatt.style.height=`${1080*s}px`;B.style.transform=`scale(${s})`;
}
window.addEventListener('resize',skaliere);
// Alle Koordinaten beziehen sich auf die 1920 × 1080 große Folie.
const fahrt = (() => {
  const svg = document.querySelector('#familienfahrt'), btn = document.querySelector('#fahrt-start');
  const paper = svg.querySelector('.papier'), fold = svg.querySelector('.falte'), edge = svg.querySelector('.kante');
  const riders = [...svg.querySelectorAll('.radler')], D = 7.9;
  let elapsed = 0, base = 0, frame = 0, active = false;
  const clamp = (v,l=0,h=1) => Math.min(h,Math.max(l,v));
  const xAt = y => 960 + (4/9)*y;
  const format = (x,y) => `${x.toFixed(2)},${y.toFixed(2)}`;
  function paint(t) {
    elapsed=clamp(t,0,D);
    // Die Spitze des Risses bleibt am Hinterrad des Vaters. Die weiße Fläche
    // öffnet sich von rechts unten; eine gekrümmte Falte läuft zur Außenkante.
    const pts = riders.map((r,k) => {
      const delay=[.22,.74,1.21][k], travel=[5.84,6.03,6.25][k];
      const u=clamp((elapsed-delay)/travel), y=1220-1370*u;
      const wobble=k===2?(21*Math.sin(u*33+.25)+8*Math.sin(u*51)):(k===1?4*Math.sin(u*13):0);
      const x=xAt(y)+[0,65,-26][k]+wobble;
      const size=(1-.23*u)*[1,.95,.75][k], phase=elapsed*[1.36,1.23,1.52][k]+k*.37;
      const lean=(k===2?6*Math.cos(u*33)+1.6*Math.cos(u*51):k===1?.8*Math.sin(u*13):0)+.35*Math.sin(phase*6.283);
      r.setAttribute('transform',`translate(${x.toFixed(2)} ${y.toFixed(2)}) rotate(${lean.toFixed(2)}) scale(${size.toFixed(4)})`);
      const crop=r.querySelector('svg'),fr=Math.floor(phase*12)%12;
      crop.setAttribute('viewBox',`${fr*200} 0 200 288`);
      return {x,y,size};
    });
    const y=clamp(pts[0].y+70*pts[0].size,-95,1080),x=xAt(y);
    let sides='M 1930,1090 L '+format(xAt(1090),1090);
    sides+=' L '+format(x,y);
    const width=1930-x, rise=Math.min(118,width*.42)*clamp((1080-y)/190), flat=clamp((y+70)/110);
    const cx=x+width*.49,cy=y+8*flat,ex=1930,ey=y-rise;
    const front=` Q ${format(cx,cy)} ${format(ex,ey)}`;
    paper.setAttribute('d',sides+front+' Z');
    const lip=Math.min(27,width*.14)*flat;
    fold.setAttribute('d',`M ${format(x,y)}${front} L ${format(ex,ey-lip*.42)} Q ${format(cx,cy-lip)} ${format(x,y)} Z`);
    edge.setAttribute('d',sides.slice(0).replace(/^M 1930,1090 L /,'M '));
    svg.style.visibility=elapsed===0?'hidden':'visible';
  }
  function tick(now){if(!active)return;paint((now-base)/1000);if(elapsed>=D){active=false;frame=0;btn.textContent='Erneut abspielen';}else frame=requestAnimationFrame(tick);}
  function stop(){if(frame)cancelAnimationFrame(frame);frame=0;active=false;}
  function reset(){stop();paint(0);btn.textContent='Animation abspielen';}
  function toggle(){if(active){stop();btn.textContent='Fortsetzen';return;}if(elapsed>=D)paint(0);active=true;base=performance.now()-elapsed*1000;btn.textContent='Pausieren';frame=requestAnimationFrame(tick);}
  btn.addEventListener('click',toggle);
  function select(k){btn.hidden=k!==0;if(k!==0)reset();}
  document.addEventListener('visibilitychange',()=>{if(document.hidden&&active)toggle()});
  reset();return {select,paint};
})();

const stapler = (()=>{
  const scene=document.querySelector('#staplerfahrt'), btn=document.querySelector('#stapler-start'),pick=s=>scene.querySelector(s);
  const vehicle=pick('.hub-wagen'),load=pick('.hub-last'),fork=pick('.hub-zinken'),rim=pick('.hub-blende'),wf=pick('.hub-rad-vorn'),wr=pick('.hub-rad-hinten');
  const D=7.6,clamp=x=>Math.max(0,Math.min(1,x)),ease=x=>{x=clamp(x);return x*x*(3-2*x)};
  let t=0, raf=0, origin=0, running=false;
  function paint(time){
    t=Math.max(0,Math.min(D,time));
    const arrival=ease(t/2.65),lift=ease((t-2.9)/1.35),depart=ease((t-4.55)/2.85);
    const haul=1250*depart, dy=-84*lift, x=-160+1115*arrival+haul, travel=x+160;
    scene.style.visibility=t===0?'hidden':'visible';
    vehicle.setAttribute('transform',`translate(${x} 1016) scale(-1 1)`);
    fork.setAttribute('transform',`translate(0 ${64+dy})`);
    load.setAttribute('transform',`translate(${haul} ${dy})`);
    rim.setAttribute('opacity',ease((t-.5)/1.4));
    wf.setAttribute('transform',`translate(50 34) rotate(${-travel*180/(27*Math.PI)})`);
    wr.setAttribute('transform',`rotate(${-travel*180/(22*Math.PI)})`);
  }
  function stop(){cancelAnimationFrame(raf);running=false;}
  function tick(now){if(!running)return;paint((now-origin)/1000);if(t>=D){stop();btn.textContent='Erneut abspielen'}else raf=requestAnimationFrame(tick)}
  function toggle(){if(running){stop();btn.textContent='Fortsetzen';return}if(t>=D)paint(0);running=true;origin=performance.now()-1000*t;btn.textContent='Pausieren';raf=requestAnimationFrame(tick)}
  function select(k){btn.hidden=k!==2;if(k!==2){stop();paint(0);btn.textContent='Animation abspielen'}}
  btn.addEventListener('click',toggle);document.addEventListener('visibilitychange',()=>{if(document.hidden&&running)toggle()});paint(0);return {paint,select};
})();

const spray=(()=>{
 const scene=document.querySelector('#sprayszene'),get=s=>scene.querySelector(s),btn=document.querySelector('#spray-start'),gun=get('.lackierpistole'),mist=get('.spruehnebel'),fog=get('.dunst'),drops=get('.tropfen'),hose=get('.druckluftschlauch'),highlight=get('.schlauchlicht'),canvas=get('#lackfeld'),ctx=canvas.getContext('2d'),NS='http://www.w3.org/2000/svg';
 const clamp=z=>Math.max(0,Math.min(1,z)),ease=z=>{z=clamp(z);return z*z*(3-2*z)},mix=(a,b,k)=>a+(b-a)*k,D=5.2;
 // Weite kreuzende Handbewegungen, kein Raster. Abtastung nach Weglänge.
 const path=document.createElementNS(NS,'path');path.setAttribute('d','M 1000 932 C 1180 818 1725 330 1880 120 S 1545 173 1165 110 Q 881 17 1075 297 C 1270 570 1730 735 1870 960 Q 1980 1118 1730 974 C 1530 861 1250 554 1028 584 Q 890 627 1080 824 C 1330 1045 1550 1125 1740 835 S 1990 513 1824 460 Q 1550 325 1325 450');const len=path.getTotalLength(),pts=Array.from({length:211},(_,i)=>path.getPointAtLength(i*len/210));
 // Die Deckung jedes Pixels folgt dem frühesten nahen Sprühstoß; fernere
 // Tropfen kommen später an. Die Fläche wird nicht als Rechteck eingeblendet.
 const W=320,H=360;canvas.width=W;canvas.height=H;const field=new Float32Array(W*H).fill(2),pix=ctx.createImageData(W,H);for(let i=0;i<W*H;i++){pix.data[i*4]=31;pix.data[i*4+1]=77;pix.data[i*4+2]=58}
 pts.forEach(({x,y},j)=>{const u=j/210;for(let row=Math.max(0,Math.floor((y-480)/3));row<Math.min(H,Math.ceil((y+480)/3));row++){for(let col=Math.max(0,Math.floor((x-960-480)/3));col<Math.min(W,Math.ceil((x-960+480)/3));col++){let dx=(960+3*col-x),dy=(row*3-y),v=u+Math.max(0,Math.hypot(dx,dy)-44)**1.7/45000,i=row*W+col;if(v<field[i])field[i]=v}}});let slow=0;for(const v of field)slow=Math.max(slow,v);const stopAt=Math.max(1,slow+.045);
 function circle(parent,r){const n=document.createElementNS(NS,'circle');n.setAttribute('r',r);parent.append(n);return n}const clouds=Array.from({length:13},(_,i)=>circle(fog,6+(i%5)*2)),fine=Array.from({length:55},(_,i)=>circle(drops,.8+(i%4)*.55));
 let t=0,raf=0,base=0,running=false;function paint(time){t=Math.min(D,Math.max(0,time));const inT=ease(t/.95),u=clamp((t-.95)/3.58),out=ease((t-4.53)/.67),index=u*210,i=Math.floor(index),a=pts[i],b=pts[Math.min(i+1,210)],px=mix(a.x,b.x,index-i),py=mix(a.y,b.y,index-i);const ang=-12+6*Math.sin(9*u)+5*Math.sin(15*u),rad=ang*Math.PI/180,x=mix(-160,px-200*Math.cos(rad),inT)+out*900,y=mix(900,py-200*Math.sin(rad),inT)+out*80;
 gun.setAttribute('transform',`translate(${x} ${y}) rotate(${ang})`);scene.style.visibility=t>0&&t<D?'visible':(t>=D?'visible':'hidden');gun.setAttribute('opacity',1-out);const endX=x-40*Math.cos(rad)-91*Math.sin(rad),endY=y-40*Math.sin(rad)+91*Math.cos(rad);const cable=`M -55,1100 C 140,1020 400,1130 ${Math.max(210,endX-370)},1083 S ${endX-60},${endY+145} ${endX},${endY}`;for(const h of [hose,highlight]){h.setAttribute('d',cable);h.setAttribute('opacity',1-out)}
 const power=ease((t-.85)/.16)*(1-ease((t-4.5)/.25));mist.setAttribute('opacity',power);for(const [array,kind] of [[clouds,0],[fine,1]])array.forEach((c,j)=>{let q=(t*(kind?2.75:1.54)+j*.618034)%1,spread=(kind?68:55)*q;let side=Math.sin(j*91.73+.65*Math.sin(t*4+j));c.setAttribute('cx',(kind?202:195)*q);c.setAttribute('cy',side*spread-6*q);c.setAttribute('opacity',(kind?.76:.36)*Math.sin(Math.PI*q));if(!kind)c.setAttribute('r',3+q*(19+j%8))});const progress=t<=.95?-.12:clamp((t-.95)/3.58)+out*(stopAt-1);for(let i=0;i<field.length;i++){const v=clamp((progress-field[i])/.04);pix.data[i*4+3]=Math.round(255*(1-ease(v)))}ctx.putImageData(pix,0,0)}
 function stop(){cancelAnimationFrame(raf);running=false}function tick(now){if(!running)return;paint((now-base)/1000);if(t>=D){stop();btn.textContent='Erneut abspielen'}else raf=requestAnimationFrame(tick)}function toggle(){if(running){stop();btn.textContent='Fortsetzen';return}if(t>=D)paint(0);running=true;base=performance.now()-t*1000;btn.textContent='Pausieren';raf=requestAnimationFrame(tick)}function select(k){btn.hidden=k!==11;if(k!==11){stop();paint(0);btn.textContent='Animation abspielen'}}btn.addEventListener('click',toggle);document.addEventListener('visibilitychange',()=>{if(document.hidden&&running)toggle()});paint(0);return {paint,select};})();

// Symbolischer Verlauf für den Kapiteltrenner, keine Simulationsergebnisse.
const kurs=(()=>{
 const layer=document.querySelector('#kursszene'),line=layer.querySelector('.kurslinie'),tip=layer.querySelector('.kurskopf'),btn=document.querySelector('#kurs-start'),ns='http://www.w3.org/2000/svg';
 const points=[[144,1080],[186,1062],[221,1069],[277,1040],[309,1048],[348,1029],[392,1034],[447,1007],[472,1019],[503,1004],[549,1009],[601,976],[636,982],[686,953],[721,964],[763,942],[792,950],[829,923],[868,932],[905,902],[929,909],[960,886],[988,864],[1010,876],[1044,813],[1062,825],[1084,791],[1110,804],[1134,745],[1160,714],[1188,751],[1212,738],[1238,776],[1260,753],[1292,692],[1310,702],[1346,633],[1368,646],[1390,610],[1416,633],[1436,622],[1466,661],[1494,619],[1520,552],[1538,570],[1560,543],[1580,553],[1608,476],[1632,451],[1650,467],[1674,410],[1698,427],[1723,387],[1750,421],[1768,409],[1796,444],[1820,384],[1846,361],[1866,306],[1884,325],[1904,281],[1920,262]];
 line.setAttribute('d','M'+points[0].join(' ')+points.slice(1,-1).map(([x,y],i)=>{const [nx,ny]=points[i+2];return ` Q${x} ${y} ${(x+nx)/2} ${(y+ny)/2}`}).join('')+' T'+points.at(-1).join(' '));const len=line.getTotalLength();line.setAttribute('stroke-dasharray',`${len} ${len+12}`);
 const bound=x=>Math.max(0,Math.min(1,x)),ease=x=>{x=bound(x);return x*x*(3-2*x)},attr=(n,o)=>Object.entries(o).forEach(([k,v])=>n.setAttribute(k,v));
 const colors=[...Array(11).fill('#81a38e'),'#e0b562'];
 function rect(group,color){const n=document.createElementNS(ns,'rect');n.setAttribute('fill',color);group.append(n);return n}
 const logo=layer.querySelector('.kurs-hsh');
 function yAt(x){let a=0,b=len;for(let j=0;j<20;j++){const mid=(a+b)/2;if(line.getPointAtLength(mid).x<x)a=mid;else b=mid}return line.getPointAtLength((a+b)/2).y}
 const bars=colors.map((c,i)=>{const x=1000+i*80,y=yAt(x);return {i,h:1080-y-23,bar:rect(layer.querySelector('.kursbalken'),c),white:rect(layer.querySelector('.kursfrei'),'white')}});
 let t=0,run=false,raf=0,base=0;const duration=6.3;
 function paint(time){t=bound(time/duration)*duration;layer.querySelector('.kursabschluss').setAttribute('opacity',t>=duration?1:0);layer.querySelector('.kurseinlass').setAttribute('x',960*ease((t-4.01)/.53));const drawn=ease(t/1.7),rise=ease((t-4.35)/1.36),head=line.getPointAtLength(drawn*len);layer.style.visibility=t===0?'hidden':'visible';line.setAttribute('stroke-dashoffset',len*(1-drawn));layer.querySelector('.kursspur').setAttribute('transform',`translate(0 ${-1110*rise})`);attr(tip,{cx:head.x,cy:head.y,opacity:(1-ease((t-1.52)/.38))});
 for(const {i,h,bar,white} of bars){const grow=ease((t-1.78-i*.055)/.74),join=ease((t-4.31)/.30),lift=ease((t-4.54-i*.044)/1.19),dy=1082*lift,x=960+80*i;attr(white,{x,y:1080-dy,width:80.05,height:dy});attr(bar,{x:x+5*(1-join),y:1080-h*grow-dy,width:70+10.05*join,height:h*grow});if(i===bars.length-1)attr(logo,{x:x+40-16,y:1080-h*grow-dy-120,opacity:ease((t-3.03)/.28)})}}
 function stop(){cancelAnimationFrame(raf);run=false}function tick(now){if(!run)return;paint((now-base)/1000);if(t>=duration){stop();btn.textContent='Erneut abspielen'}else raf=requestAnimationFrame(tick)}
 function toggle(){if(run){stop();btn.textContent='Fortsetzen';return}if(t>=duration)paint(0);run=true;base=performance.now()-1000*t;btn.textContent='Pausieren';raf=requestAnimationFrame(tick)}function select(k){btn.hidden=k!==15;if(k!==15){stop();paint(0);btn.textContent='Animation abspielen'}}btn.addEventListener('click',toggle);document.addEventListener('visibilitychange',()=>{if(document.hidden&&run)toggle()});paint(0);return {paint,select};})();

const stoppuhr=(()=>{
 const layer=document.querySelector('#stoppuhrszene'),q=s=>layer.querySelector(s),btn=document.querySelector('#uhr-start'),ticks=q('.uhrskala'),marks=[...layer.querySelectorAll('.strichliste path')];
 for(let i=0;i<60;i++){const n=document.createElementNS(layer.namespaceURI,'path');n.setAttribute('d',`M0 -110v${i%5===0?8:3}`);n.setAttribute('stroke-width',i%5===0?'2.6':'1.2');n.setAttribute('transform',`rotate(${6*i})`);ticks.append(n)}
 const lens=marks.map(n=>n.getTotalLength()),cap=v=>Math.min(1,Math.max(0,v)),ease=v=>{v=cap(v);return v*v*(3-2*v)},duration=6.32;
 let t=0,run=false,base=0,raf=0;
 function paint(value){t=Math.min(duration,Math.max(0,value));const place=ease(t/.62),settle=Math.sin(Math.PI*cap((t-.62)/.23)),ms=Math.max(0,Math.min(5000,Math.round((t-.76)*1000))),push=cap((t-5.88)/.44)**1.30;
 q('.messfreigabe').setAttribute('width',Math.min(960,961*push));q('.messblatt').setAttribute('transform',`translate(${961*push} 0)`);q('.uhrkoerper').setAttribute('transform',`translate(${1410+54*(1-place)} ${445-118*(1-place)+3*settle}) rotate(${-4-14*(1-place)}) scale(${1+.13*(1-place)} ${.95+.18*(1-place)-.025*settle})`);q('.uhrkoerper').setAttribute('opacity',ease(t/.32));q('.uhrschatten').setAttribute('opacity',place*.29);q('.uhrzeit').textContent=String(Math.floor(ms/1000)).padStart(2,'0')+','+String(ms%1000).padStart(3,'0');q('.uhrzeiger').setAttribute('transform',`rotate(${ms*.36})`);
 marks.forEach((mark,i)=>{const u=ease((t-(.76+i+1))/(i<4?.19:.175)),len=lens[i];mark.setAttribute('visibility',u?'visible':'hidden');mark.setAttribute('stroke-dasharray',`${len} ${len+10}`);mark.setAttribute('stroke-dashoffset',len*(1-u))})}
 function stop(){cancelAnimationFrame(raf);run=false}function tick(now){if(!run)return;paint((now-base)/1000);if(t>=duration){stop();btn.textContent='Erneut abspielen'}else raf=requestAnimationFrame(tick)}
 function toggle(){if(run){stop();btn.textContent='Fortsetzen';return}if(t>=duration)paint(0);run=true;base=performance.now()-1000*t;btn.textContent='Pausieren';raf=requestAnimationFrame(tick)}function select(k){btn.hidden=k!==7;if(k!==7){stop();paint(0);btn.textContent='Animation abspielen'}}btn.addEventListener('click',toggle);document.addEventListener('visibilitychange',()=>{if(document.hidden&&run)toggle()});paint(0);return {paint,select};})();


const finale=(()=>{
 const scene=document.querySelector('#kooperationsherz'),q=s=>scene.querySelector(s),btn=document.querySelector('#herz-start'),thanks=document.querySelector('.schluss h2');
 const clamp=x=>Math.min(1,Math.max(0,x)),ease=x=>{x=clamp(x);return x*x*(3-2*x)},mix=(a,b,u)=>a+(b-a)*u;
 // Einmal zugeordnete Konturpunkte bewegen sich durchgehend von der Marke zur Herzform.
 const lerpPath=(a,b,u)=>{let i=0,nums=b.match(/-?\d+(?:\.\d+)?/g).map(Number);return a.replace(/-?\d+(?:\.\d+)?/g,v=>mix(+v,nums[i++],u).toFixed(2))};
 const segments=[];function part(sel,a,b){segments.push([q(sel),a,b])}
 part('.m-korpus','M67 0 C67 -37 37 -67 0 -67 C-37 -67 -67 -37 -67 0 C-67 37 -37 67 0 67 C37 67 67 37 67 0 Z','M2 -54 C-35 -122 -96 -151 -146 -115 C-193 -78 -165 -14 -128 33 C-89 84 -34 130 0 162 C-6 101 24 3 2 -54 Z');
 part('.m-schnitt','M-78 57 L-26 -28 Q-23 -33 -21 -27 L-3 7 L28 -33 Q31 -37 33 -31 L62 50','M-149 29 L-111 -55 Q-108 -62 -104 -55 L-81 -7 L-49 -59 Q-46 -65 -43 -57 L-9 106');
 // Die beiden H-Schenkel, der Steg und der Unterstrich beginnen an den gemessenen PNG-Koordinaten.
 function box(x,y,w,h){return `M${x} ${y} C${x} ${y} ${x+w} ${y} ${x+w} ${y} C${x+w} ${y} ${x+w} ${y+h} ${x+w} ${y+h} C${x+w} ${y+h} ${x} ${y+h} ${x} ${y+h} C${x} ${y+h} ${x} ${y} ${x} ${y} Z`}
 part('.h-innen',box(7,-67.6,15.5,102.4),'M-9 -60 C-6 -79 12 -84 21 -66 C49 -9 19 89 3 148 C0 153 -2 159 0 162 C-15 103 9 12 -9 -60 Z');
 part('.h-aussen',box(59,-67.6,15.5,102.4),'M46 -83 C50 -108 107 -156 146 -116 C213 -51 120 64 16 148 C12 151 5 158 0 162 C49 98 173 -26 46 -83 Z');
 part('.fusion-h-steg',box(22,-24.7,38,14.6),'M18 -1 C43 -6 92 -33 110 -48 C115 -41 116 -33 114 -23 C94 -2 47 21 15 29 C14 15 17 4 18 -1 Z');
 part('.h-strich',box(7,52,67.5,15.5),'M3 146 C25 133 60 99 80 78 C65 99 19 147 0 166 C-2 161 -1 154 3 146 C3 146 3 146 3 146 Z');
 const duration=8.1;let t=0,run=false,id=0,base=0; function beat(at){let u=(t-at)/.57;return u<0||u>1?0:u<.35?ease(u/.35):1-ease((u-.35)/.65)}
 function paint(time){t=clamp(time/duration)*duration;const m=ease((t-1.25)/3.17),a=ease((t-.93)/.84),travel=ease((t-1.25)/3.17),p=beat(4.82);q('.partnerschaft').setAttribute('opacity',1-ease((t-1)/.7));q('.gruppe-m').setAttribute('transform',`translate(${-177*(1-travel)} 0)`);q('.gruppe-hsh').setAttribute('transform',`translate(${110*(1-travel)} 0)`);q('.m-original').setAttribute('opacity',1-a);q('.h-original').setAttribute('opacity',1-a);q('.m-material').setAttribute('opacity',a);q('.h-material').setAttribute('opacity',a);q('.facette').setAttribute('opacity',m*.36);for(const [el,start,end] of segments)el.setAttribute('d',lerpPath(start,end,m));q('.herzschlag').setAttribute('transform',`scale(${1+.12*p})`);q('.licht').setAttribute('opacity',m*(.6+.28*p));const text=ease((t-(4.82+.57))/.50);thanks.style.opacity=text;thanks.style.transform=`translateY(${9*(1-text)}px)`}
 function stop(){cancelAnimationFrame(id);run=false}function tick(now){if(!run)return;paint((now-base)/1000);if(t>=duration){stop();btn.textContent='Erneut abspielen'}else id=requestAnimationFrame(tick)}function toggle(){if(run){stop();btn.textContent='Fortsetzen';return}if(t>=duration)paint(0);run=true;base=performance.now()-1000*t;btn.textContent='Pausieren';id=requestAnimationFrame(tick)}function select(k){btn.hidden=k!==19;if(k!==19){stop();paint(0);btn.textContent='Animation abspielen'}}btn.addEventListener('click',toggle);document.addEventListener('visibilitychange',()=>{if(document.hidden&&run)toggle()});paint(0);return {paint,select};})();

document.addEventListener('keydown',e=>{const d=e.key==='ArrowUp'?1:e.key==='ArrowDown'?-1:0;if(!d||e.defaultPrevented||e.altKey||e.ctrlKey||e.metaKey||e.shiftKey||document.querySelector('dialog[open]')||e.target.closest?.('input,textarea,select,[contenteditable]:not([contenteditable=false])'))return;e.preventDefault();if(e.repeat)return;const k=FS.findIndex(s=>s.classList.contains('aktiv'));if(k===6&&dbStep(d))return;if(k===engpass.index&&engpass.step(d))return;if(k===istIndex&&istSchritte.step(d))return;if(k===tourIndex&&schichtTour.step(d))return;const next=k+d;if(FS[next])zeige(next,d<0)});
new ResizeObserver(skaliere).observe(V);skaliere();zeige(0);
