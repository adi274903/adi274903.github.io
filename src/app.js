(()=>{var d=document,h=d.documentElement,$=(s,r)=>[].slice.call((r||d).querySelectorAll(s));
/* theme */
$("#tg,.tgf").forEach(function(tg){tg.onclick=function(){var dark=(h.dataset.theme||"dark")==="dark";h.dataset.theme=dark?"light":"dark";try{localStorage.setItem("th",h.dataset.theme)}catch(e){}}});
/* reveal each part of a section once as it arrives */
var rv=$("[data-reveal]");
if("IntersectionObserver"in window){var io=new IntersectionObserver(function(es){es.forEach(function(x){if(x.isIntersecting){x.target.classList.add("is-in");io.unobserve(x.target)}})},{rootMargin:"0px 0px -8% 0px",threshold:.08});
 rv.forEach(function(e,i){e.style.setProperty("--i",i%4);io.observe(e)});
 addEventListener("load",function(){setTimeout(function(){rv.forEach(function(e){var r=e.getBoundingClientRect();if(r.top<innerHeight&&r.bottom>0)e.classList.add("is-in")})},2200)})}
else rv.forEach(function(e){e.classList.add("is-in")});
/* work filters: show the cards that carry the chosen category */
var fb=$("#filters button"),cards=$("#cards .card");
function filt(k){
 fb.forEach(function(b){b.setAttribute("aria-pressed",b.dataset.f===k)});
 cards.forEach(function(c){c.hidden=!(k==="all"||(" "+c.dataset.cat+" ").indexOf(" "+k+" ")>-1)});
}
fb.forEach(function(b){b.onclick=function(){filt(b.dataset.f);history.replaceState(null,"",b.dataset.f==="all"?location.pathname:"#"+b.dataset.f)}});
var hk=location.hash.slice(1);if(hk&&fb.some(function(b){return b.dataset.f===hk}))filt(hk);
/* the live thing: compare Med-Qwen with one model at a time */
var cmp=d.getElementById("cmp"),pk=d.getElementById("pick"),vd=d.getElementById("verdict");
if(cmp&&pk){
 var heads=$("thead th",cmp),rows=$("tbody tr",cmp);
 var opts=[["all","All models"],["1",heads[2].textContent],["3",heads[3].textContent],["4",heads[4].textContent]];
 function sel(v){
  cmp.dataset.sel=v;
  $("button",pk).forEach(function(b){b.setAttribute("aria-pressed",b.dataset.v===v)});
  var cols=v==="all"?[1,3,4]:[+v],won=0,lost=[];
  rows.forEach(function(r){
   var c=$("td",r),vals={};c.forEach(function(td){vals[td.className.match(/c(\d)/)[1]]=parseFloat(td.dataset.v);td.classList.remove("best")});
   var show=[2].concat(cols),best=Math.max.apply(null,show.map(function(k){return vals[k]}));
   c.forEach(function(td){var k=td.className.match(/c(\d)/)[1];if(show.indexOf(+k)>-1&&vals[k]===best)td.classList.add("best")});
   if(v!=="all"){if(vals[2]>vals[v])won++;else lost.push($("th",r)[0].textContent)}
  });
  if(v==="all"){vd.innerHTML=vd.dataset.all}
  else{var nm=opts.filter(function(o){return o[0]===v})[0][1];vd.innerHTML="Med-Qwen beats "+nm+" on <em>"+won+" of "+rows.length+"</em> benchmarks."+(lost.length?" It trails on "+lost.join(", ")+".":"")}
 }
 vd.dataset.all=vd.innerHTML;
 opts.forEach(function(o){var b=d.createElement("button");b.type="button";b.dataset.v=o[0];b.textContent=o[1];b.onclick=function(){sel(o[0])};pk.appendChild(b)});
 pk.hidden=false;sel("all");
}
})();
