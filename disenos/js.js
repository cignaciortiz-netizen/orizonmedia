document.querySelectorAll('video').forEach(v=>{v.muted=true;v.loop=true;v.playsInline=true;});
const io=new IntersectionObserver(es=>es.forEach(e=>{const v=e.target;if(e.isIntersecting){v.play().catch(()=>{})}else v.pause()}),{threshold:.25});
document.querySelectorAll('video').forEach(v=>io.observe(v));
const r=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting){e.target.classList.add('in');r.unobserve(e.target)}}),{threshold:.12});
document.querySelectorAll('.rv').forEach(x=>r.observe(x));
