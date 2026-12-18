const beats=[...document.querySelectorAll('.beat')];
const durations=beats.map(beat=>Number(beat.dataset.duration));
const starts=[];let total=0;for(const d of durations){starts.push(total);total+=d}
const runway=document.querySelector('.runway');
const exposure=document.querySelector('.exposure');
const blackout=document.querySelector('.blackout');
const lightLeak=document.querySelector('.light-leak');
const vignette=document.querySelector('.vignette');
const grain=document.querySelector('.grain');
const noise=document.querySelector('#film-grain feTurbulence');
const reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;
const soundPlan=JSON.parse(document.querySelector('#soundtrack-plan').textContent);
const soundToggle=document.querySelector('#sound-toggle');
const soundLabel=soundToggle.querySelector('.sound-label');
const soundBuffers=new Map();
let audioContext=null,soundOn=false,desiredCue=null,playingSound=null,soundSerial=0;
let active=-1,scheduled=false;
const clamp=x=>Math.max(0,Math.min(1,x));
const pulse=(p,start,peak,end)=>p<=start||p>=end?0:p<peak?(p-start)/(peak-start):(end-p)/(end-peak);

function cueFor(beat){
 if(!beat||beat.dataset.kind==='credits')return null;
 const sequence=soundPlan[beat.dataset.film]||[];
 const time=Number(beat.dataset.time);
 let cue=null;
 for(const entry of sequence){if(entry.at<=time)cue=entry.cue;else break}
 return cue;
}
function soundBuffer(cue){
 if(!soundBuffers.has(cue)){
  const audio=document.getElementById(`sound-${cue}`);
  const promise=fetch(audio.src).then(response=>response.arrayBuffer()).then(data=>audioContext.decodeAudioData(data));
  soundBuffers.set(cue,promise);
 }
 return soundBuffers.get(cue);
}
function setSoundCue(cue){
 if(!soundOn)cue=null;
 if(cue===desiredCue)return;
 desiredCue=cue;
 const serial=++soundSerial;
 if(playingSound){
  const {source,gain}=playingSound;
  const now=audioContext.currentTime;
  gain.gain.cancelScheduledValues(now);
  gain.gain.setValueAtTime(gain.gain.value,now);
  gain.gain.linearRampToValueAtTime(0,now+1.25);
  source.stop(now+1.3);
  playingSound=null;
 }
 if(!cue||!audioContext)return;
 soundBuffer(cue).then(buffer=>{
  if(serial!==soundSerial||!soundOn)return;
  const source=audioContext.createBufferSource();
  const gain=audioContext.createGain();
  source.buffer=buffer;
  source.loop=true;
  gain.gain.setValueAtTime(0,audioContext.currentTime);
  gain.gain.linearRampToValueAtTime(.34,audioContext.currentTime+1.25);
  source.connect(gain).connect(audioContext.destination);
  source.start();
  playingSound={source,gain};
 }).catch(()=>{
  if(serial!==soundSerial)return;
  soundOn=false;desiredCue=null;
  soundToggle.setAttribute('aria-pressed','false');
  soundToggle.setAttribute('aria-label','Turn on the film soundtrack');
  soundLabel.textContent='Sound on';
 });
}
soundToggle.addEventListener('click',async()=>{
 if(soundOn){
  soundOn=false;
  soundToggle.setAttribute('aria-pressed','false');
  soundToggle.setAttribute('aria-label','Turn on the film soundtrack');
  soundLabel.textContent='Sound on';
  setSoundCue(null);
  return;
 }
 const Context=window.AudioContext||window.webkitAudioContext;
 if(!Context)return;
 audioContext=audioContext||new Context();
 await audioContext.resume();
 soundOn=true;
 soundToggle.setAttribute('aria-pressed','true');
 soundToggle.setAttribute('aria-label','Turn off the film soundtrack');
 soundLabel.textContent='Sound off';
 setSoundCue(cueFor(beats[active]));
});

function render(){
 const u=Math.max(0,scrollY/innerHeight);
 let index=beats.length-1;
 for(let i=0;i<beats.length;i++){if(u<starts[i]+durations[i]){index=i;break}}
 const beat=beats[index];
 if(index!==active){
  if(active>=0){beats[active].classList.remove('visible');beats[active].style.opacity=0}
  beat.classList.add('visible');active=index;
  if(soundOn)setSoundCue(cueFor(beat));
  if(!reduced)noise.setAttribute('seed',String(5+index%17));
 }

 const p=clamp((u-starts[index])/durations[index]);
 const kind=beat.dataset.kind;
 const enter=index===0?1:clamp(p/.16),leave=clamp((1-p)/.17);
 beat.style.opacity=reduced||kind==='photo'?1:Math.min(enter,leave);
 if(kind==='photo'&&index===beats.length-1&&!reduced)beat.style.opacity=clamp((1-p)/.24);

 if(kind==='credits'){
  beat.style.opacity=1;
  const roll=beat.querySelector('.credits-roll');
  const distance=innerHeight+roll.offsetHeight;
  roll.style.transform=`translate3d(0,${((1-p)*distance-roll.offsetHeight).toFixed(2)}px,0)`;
 }else if(kind==='intro'){
  const end=reduced?1:clamp((.94-p)/.18);
  beat.querySelector('h1').style.opacity=reduced?1:(.42+.58*clamp(p/.2))*end;
  beat.querySelector('.intro-author').style.opacity=reduced?1:clamp((p-.22)/.17)*end;
  beat.querySelector('.intro-copy').style.transform=reduced?'none':`translateY(${(-8*p).toFixed(2)}px) scale(${(.94+.11*p).toFixed(3)})`;
 }else if(kind==='text'){
   beat.querySelectorAll('.original .line').forEach((line,i)=>{
    const value=reduced?1:clamp((p-(.12+i*.045))/.13);
    line.style.opacity=value;
    line.style.transform=reduced?'none':`translateY(${((1-value)*11).toFixed(2)}px)`;
   });
   beat.querySelectorAll('.translation .line').forEach((line,i)=>{
    const value=reduced?1:clamp((p-(.36+i*.045))/.13);
    line.style.opacity=value;
    line.style.transform=reduced?'none':`translateY(${((1-value)*9).toFixed(2)}px)`;
   });
   beat.querySelector('.copy').style.transform=reduced?'none':`translateY(${((1-p)*8).toFixed(2)}px)`;
 }else{
  const win=beat.querySelector('.image-window');
  const images=win.querySelectorAll('img');
  const reveal=beat.dataset.reveal==='true';
  const zoom=kind==='card' ? 1+.07*p : beat.dataset.framing==='document' ? 1 : reveal ? .58+.68*p : kind==='photo'&&beat.dataset.transition==='cut' ? .98+.14*p : 1+.2*p;
  const drift=kind==='photo'&&!reveal&&!reduced?(p-.5)*12*(index%2?1:-1):0;
  win.style.transform=reduced?'none':`translate3d(${drift.toFixed(2)}px,0,0) scale(${zoom.toFixed(4)})`;
  const caption=beat.querySelector('.caption');
  if(caption)caption.style.opacity=reduced?1:clamp((p-.16)/.18);

  if(kind==='photo'){
   const transition=beat.dataset.transition||'cut';
   const opening=clamp(p/.34);
   const gap=(44*(1-opening)).toFixed(2);
   win.style.clipPath=!reduced&&transition==='gate'?`inset(${gap}% 0 ${gap}% 0)`:
    !reduced&&transition==='slit'?`inset(0 ${(48*(1-opening)).toFixed(2)}% 0 ${(48*(1-opening)).toFixed(2)}%)`:
    !reduced&&transition==='wipe'?`inset(0 ${(100*(1-opening)).toFixed(2)}% 0 0)`:
    !reduced&&transition==='iris'?`circle(${(2+84*opening).toFixed(2)}% at 50% 50%)`:'none';
   if(transition==='split'){
    const panels=win.querySelectorAll('.split-panel');
    const offset=reduced?0:52*(1-opening);
    panels[0].style.transform=`translateX(${-offset}vw)`;
    panels[1].style.transform=`translateX(${offset}vw)`;
   }
   if(transition==='splice'){
    const panels=win.querySelectorAll('.splice-panel');
    const offset=reduced?0:106*(1-opening);
    panels.forEach((panel,i)=>panel.style.transform=`translateX(${i===1?offset:-offset}vw)`);
   }
   if(transition==='triptych'){
    win.querySelectorAll('.triptych-panel').forEach((panel,i)=>{
     const offset=reduced?0:112*(1-opening)*(i===1?-1:1);
     panel.style.transform=`translateY(${offset.toFixed(2)}vh)`;
    });
   }
   if(transition==='whip'&&!reduced){
    const direction=index%2?1:-1;
    win.style.transform=`translate3d(${(direction*36*(1-opening)).toFixed(2)}vw,0,0) scale(${zoom.toFixed(4)})`;
   }
   if(transition==='dissolve'){
    win.querySelector('.ghost-image').style.opacity=reduced?0:(1-clamp(p/.58)).toFixed(3);
   }
   if(transition==='echo'){
    const ghost=win.querySelector('.ghost-image');
    ghost.style.opacity=reduced?0:(.78*(1-clamp(p/.43))).toFixed(3);
    ghost.style.transform=reduced?'none':`translate3d(${(18*(1-opening)).toFixed(2)}vw,${(5*(1-opening)).toFixed(2)}vh,0)`;
   }
   if(beat.dataset.framing==='ledger'){
    const shift=reduced?0:(.5-p)*innerHeight*.85;
    images.forEach(img=>img.style.transform=`translateY(${shift.toFixed(2)}px) scale(1.33)`);
   }
   const flash=beat.dataset.flash||(transition==='cut'||transition==='dissolve'?'none':'single');
   let white=0,dark=0,beam=0;
   if(!reduced){
    const first=pulse(p,0,.065,.32);
    if(flash==='single')white=first*({exposure:.98,gate:.76,iris:.88,frame:.84,focus:.7,negative:.7,wipe:.72,split:.84,splice:.9,triptych:.72,slit:.76,echo:.38,whip:.8}[transition]||.88);
    if(flash==='double')white=Math.max(.96*pulse(p,0,.045,.17),.86*pulse(p,.19,.25,.38));
    if(flash==='shutter'){
     white=.95*pulse(p,0,.045,.17);
     dark=.92*pulse(p,.15,.21,.32);
    }
    if(flash==='sweep'){
     white=.42*pulse(p,0,.045,.14);
     beam=.96*pulse(p,0,.16,.36);
    }
   }
   exposure.style.opacity=white.toFixed(3);
   blackout.style.opacity=dark.toFixed(3);
   lightLeak.style.opacity=beam.toFixed(3);
   lightLeak.style.transform=`translate3d(${(160*clamp(p/.36)).toFixed(2)}vw,0,0)`;
   const recovery=clamp(p/.32);
   const imageFilter=reduced||transition==='cut'||transition==='dissolve'||transition==='echo'?'none':
    transition==='focus'?`blur(${(8*(1-recovery)).toFixed(2)}px) brightness(${(1.35-.35*recovery).toFixed(3)})`:
    transition==='whip'?`blur(${(13*(1-recovery)).toFixed(2)}px) contrast(${(.72+.28*recovery).toFixed(3)})`:
    transition==='negative'?`invert(${(1-recovery).toFixed(3)}) contrast(${(.7+.3*recovery).toFixed(3)})`:
    `brightness(${(2.1-1.1*recovery).toFixed(3)}) contrast(${(.56+.44*recovery).toFixed(3)})`;
   images.forEach(img=>img.style.filter=imageFilter);
   vignette.style.opacity=reduced?0:(.12+.4*clamp((p-.17)/.48)).toFixed(3);
   grain.style.opacity=reduced?0:(transition==='cut'?.085:.055).toFixed(3);
  }else{
   win.style.clipPath='none';
   images.forEach(img=>img.style.filter='none');
  }
 }
 if(kind!=='photo'){
  exposure.style.opacity=0;
  blackout.style.opacity=0;
  lightLeak.style.opacity=0;
  vignette.style.opacity=0;
  grain.style.opacity=reduced?0:kind==='card'?.035:.02;
 }
 scheduled=false;
}
function size(){runway.style.height=Math.ceil((total+1)*innerHeight)+'px';render()}
addEventListener('scroll',()=>{if(!scheduled){scheduled=true;requestAnimationFrame(render)}},{passive:true});
addEventListener('resize',size);
size();
