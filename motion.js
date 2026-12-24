/* Motion layer: see motion.css. index.html calls motion.scan() after it renders projects. */
window.motion=(()=>{
  const root=document.documentElement;
  const reduce=matchMedia('(prefers-reduced-motion:reduce)');
  const on=!reduce.matches&&'IntersectionObserver' in window;
  if(on)root.classList.add('mo');
  reduce.addEventListener('change',e=>{if(e.matches)root.classList.remove('mo')});
  const $=(s,r=document)=>[...r.querySelectorAll(s)];
  const index=els=>els.forEach((e,i)=>e.style.setProperty('--i',i));

  // Wrap each word so it can rise out of its line. Text and inner tags stay as they are.
  function split(h){
    if(!h||h.querySelector('.w'))return;
    const walk=document.createTreeWalker(h,NodeFilter.SHOW_TEXT),texts=[];
    while(walk.nextNode())texts.push(walk.currentNode);
    let i=0;
    texts.forEach(t=>{
      const f=document.createDocumentFragment();
      t.data.split(/(\s+)/).forEach(s=>{
        if(!s.trim()){f.append(s);return}
        const w=document.createElement('i'),b=document.createElement('b');
        w.className='w';b.textContent=s;b.style.setProperty('--i',i++);w.append(b);f.append(w);
      });
      t.replaceWith(f);
    });
  }

  // Reveal on entry. Items that arrive together are staggered; items already passed just show.
  const io=on&&new IntersectionObserver(es=>{
    let n=0;
    es.forEach(e=>{
      const passed=e.boundingClientRect.bottom<0;
      if(!e.isIntersecting&&!passed)return;
      if(passed)e.target.classList.add('still');
      else e.target.style.setProperty('--d',Math.min(n++,5)*80+'ms');
      e.target.classList.add('in');io.unobserve(e.target);
    });
  },{rootMargin:'0px 0px -10% 0px',threshold:.08});
  const watch=els=>els.forEach(e=>io.observe(e));

  // RAWY tee
  const spins=new Set();let ticking=false;
  function draw(s){
    const f=((Math.round(s.a/9)%40)+40)%40;
    if(f!==s.f){s.f=f;s.i.style.backgroundPosition=`${f%8/7*100}% ${Math.floor(f/8)/4*100}%`}
  }
  function tick(){
    ticking=false;let more=false;
    spins.forEach(s=>{
      if(!s.el.isConnected){spins.delete(s);return}
      const r=s.el.getBoundingClientRect(),h=innerHeight;
      if(r.bottom<-100||r.top>h+100)return;
      const scroll=on?180-((r.top+r.height/2)/h-.68)*300:0;
      const to=scroll+s.drag,d=to-s.a;
      s.a+=on&&!s.held?d*.16:d;draw(s);
      if(Math.abs(to-s.a)>.5)more=true;
    });
    if(more)ask();
  }
  function ask(){if(!ticking){ticking=true;requestAnimationFrame(tick)}}
  addEventListener('scroll',ask,{passive:true});addEventListener('resize',ask);
  function spin(el){
    const s={el,i:el.querySelector('i'),a:on?90:0,f:-1,drag:0,held:false};let x=0;
    el.addEventListener('pointerdown',e=>{s.held=true;x=e.clientX;el.setPointerCapture(e.pointerId)});
    el.addEventListener('pointermove',e=>{if(!s.held)return;s.drag-=(e.clientX-x)*1.1;x=e.clientX;ask()});
    ['pointerup','pointercancel'].forEach(t=>el.addEventListener(t,()=>{s.held=false}));
    spins.add(s);draw(s);ask();
  }

  function scan(still){
    $('.spin').forEach(e=>{if(!e.dataset.on){e.dataset.on=1;spin(e)}});
    if(!on)return;
    $('.feat').forEach(f=>{
      index($('.dev',f));index($('.tees img',f));
      if(still)f.classList.add('in','still');
    });
    if(!still){$('#work .grid .card').forEach(c=>c.classList.add('rv'));watch($('.feat:not(.in),#work .grid .card:not(.in)'))}
  }

  function start(){
    // Nav dot
    const nav=document.querySelector('.nav'),links=$('a',nav),dot=document.createElement('i');
    dot.className='dot';dot.setAttribute('aria-hidden','true');nav.append(dot);
    const secs=links.map(a=>document.querySelector(a.getAttribute('href')));
    let cur=-2;
    const mark=force=>{
      let k=-1;secs.forEach((s,i)=>{if(s.getBoundingClientRect().top<innerHeight*.4)k=i});
      if(scrollY+innerHeight>=root.scrollHeight-4)k=secs.length-1;
      if(k===cur&&force!==true)return;cur=k;
      links.forEach((a,i)=>i===k?a.setAttribute('aria-current','true'):a.removeAttribute('aria-current'));
      dot.style.opacity=k<0?0:1;
      if(k>=0)dot.style.transform=`translateX(${links[k].offsetLeft+links[k].offsetWidth/2-3}px)`;
    };
    addEventListener('scroll',mark,{passive:true});addEventListener('resize',()=>mark(true));
    new MutationObserver(()=>requestAnimationFrame(()=>mark(true))).observe(root,{attributes:true,attributeFilter:['lang']});
    document.fonts&&document.fonts.ready.then(()=>mark(true));mark();
    if(!on)return;

    split(document.querySelector('.hero h1'));root.classList.add('ready');split(document.querySelector('.contact h2'));
    $('.svc article svg').forEach(s=>{index([...s.children]);[...s.children].forEach(c=>c.setAttribute('pathLength',1))});
    const text=$('.head>div:first-child,.filters,.about h2,.about .wrap>div:last-child>*,.contact .wrap>p,.contact .links');
    text.forEach(e=>e.classList.add('text'));
    const rv=[...text,...$('.svc article,.me')];
    rv.forEach(e=>e.classList.add('rv'));
    watch([...rv,...$('.steps,.contact h2')]);

    // On phones the stand sits below the fold, so its phone and labels wait until it is in view
    const stand=document.querySelector('.stand');
    const so=new IntersectionObserver(e=>{if(e.some(x=>x.isIntersecting||x.boundingClientRect.bottom<0)){stand.classList.add('in');so.disconnect()}},{threshold:.4});
    so.observe(stand);

    // Count up the first fact
    const n=document.querySelector('.facts strong'),end=n&&/^\d+$/.test(n.textContent)?+n.textContent:0;
    if(end){
      const t0=performance.now()+650;n.style.fontVariantNumeric='tabular-nums';
      const step=t=>{const p=Math.min(1,Math.max(0,(t-t0)/1100));n.textContent=Math.round(end*(1-(1-p)**3));if(p<1)requestAnimationFrame(step)};
      requestAnimationFrame(step);
    }

    // The stand leans towards the pointer
    const hero=document.querySelector('.hero');
    if(matchMedia('(hover:hover) and (pointer:fine)').matches){
      let tx=0,ty=0,x=0,y=0,run=false;
      const go=()=>{x+=(tx-x)*.08;y+=(ty-y)*.08;
        stand.style.setProperty('--ry',x.toFixed(2)+'deg');stand.style.setProperty('--rx',y.toFixed(2)+'deg');
        run=Math.abs(tx-x)+Math.abs(ty-y)>.02;if(run)requestAnimationFrame(go)};
      const kick=()=>{if(!run){run=true;requestAnimationFrame(go)}};
      hero.addEventListener('pointermove',e=>{const r=hero.getBoundingClientRect();tx=((e.clientX-r.left)/r.width-.5)*14;ty=(.5-(e.clientY-r.top)/r.height)*9;kick()});
      hero.addEventListener('pointerleave',()=>{tx=ty=0;kick()});
    }
  }
  return {scan,start};
})();
