const D=JSON.parse(document.getElementById('data').textContent),T=D.t,P=D.policy,L=D.lesson;
const $=id=>document.getElementById(id);
function rng(a){return function(){a|=0;a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}
function offChance(rows){let off=0,seen=0,w=1;for(let i=rows.length-1;i>=0;i--){const a=rows[i].a;off+=w*({ok:0,edit:1,no:1,missed:2}[a]);seen+=w*(a==='missed'?2:1);w*=P.decay}return(off+P.prior*0.5)/(seen+P.prior)}
function decide(rule,gate,rows,run){
  if(gate.kind==='consent')return{ask:true,why:T.consent};
  if(rule==='always')return{ask:true,why:T.alwaysWhy};
  if(rule==='streak3'){let s=0;for(let i=rows.length-1;i>=0&&rows[i].a==='ok';i--)s++;return s>=3?{ask:false,why:T.streakSkip}:{ask:true,why:T.streakAsk.replace('{n}',s)}}
  const c=offChance(rows),trusted=rows.length>=P.min_answers&&c<=P.max_off;
  const last=rows.length?rows[rows.length-1].run:0,spot=trusted&&run-last>=P.spot_every;
  if(spot)return{ask:true,chance:c,why:T.spot};
  if(trusted)return{ask:false,chance:c,why:T.trusted.replace('{p}',Math.round(c*100))};
  return{ask:true,chance:c,why:rows.length<P.min_answers?T.learning.replace('{n}',rows.length).replace('{m}',P.min_answers):T.changes.replace('{p}',Math.round(c*100))}}
let S;
function reset(){const a=D.apps[$('app').value];S={a,rule:$('rule').value,run:1,gates:{},backs:[],queue:[],assumed:[],sent:[],log:[]};a.stages.forEach(s=>{if(s.gate)S.gates[s.id]=[]});render();startRun()}
function lessons(){const from=S.run-L.runs,c={};S.backs.filter(b=>b.run>from).forEach(b=>{const k=b.from+'>'+b.to;c[k]=(c[k]||0)+1});return Object.entries(c).filter(([k,n])=>n>=L.min).map(([k,n])=>{const[f,t]=k.split('>');return{f,t,n}})}
function label(id){return S.a.stages.find(s=>s.id===id).label}
function startRun(){S.queue=S.a.stages.filter(s=>s.gate).map(s=>({s,d:decide(S.rule,s.gate,S.gates[s.id],S.run)}));S.assumed=[];S.sent=[];step()}
function step(){const box=$('stage');box.innerHTML='';
  while(S.queue.length&&!S.queue[0].d.ask){const q=S.queue.shift();S.assumed.push(q)}
  if(S.queue.length){const q=S.queue[0];box.innerHTML='<p class="tk">'+T.run+' '+S.run+' · '+esc(q.s.label)+'</p><p class="tq">'+esc(q.s.gate.ask)+'</p><p class="tw">'+esc(q.d.why)+'</p>';
    const b1=btn(T.ok,'dark',()=>answer(q,'ok')),b2=btn(q.s.gate.kind==='consent'?T.no:T.edit,'',()=>answer(q,'edit'));box.append(b1,b2);return}
  box.innerHTML='<p class="tk">'+T.run+' '+S.run+' · '+esc(T.making)+'</p>';
  const ls=lessons();if(ls.length){box.innerHTML+='<p class="tw">'+esc(T.lessonsNow)+'</p><ul>'+ls.map(l=>'<li>'+esc(T.lesson.replace('{t}',label(l.t)).replace('{f}',label(l.f)).replace('{n}',l.n))+'</li>').join('')+'</ul>'}
  const backs=[];S.a.stages.forEach(s=>(s.backs||[]).forEach(b=>backs.push({s,b})));
  if(backs.length){box.innerHTML+='<p class="tw">'+esc(T.backAsk)+'</p>';backs.forEach(({s,b})=>{const done=S.sent.some(x=>x.from===s.id&&x.to===b.to);const e=btn((done?'✓ ':'')+T.back.replace('{f}',s.label).replace('{t}',label(b.to))+' · '+b.when,done?'on':'',()=>{if(!done){S.sent.push({from:s.id,to:b.to,run:S.run});S.backs.push({from:s.id,to:b.to,run:S.run})}step()});e.classList.add('wide');box.append(e)})}
  box.append(btn(T.deliver,'dark',deliver))}
function answer(q,a){S.gates[q.s.id].push({a,run:S.run});S.log.unshift(T.run+' '+S.run+': '+q.s.label+' → '+(a==='ok'?T.ok:T.edit));S.queue.shift();render();step()}
function deliver(){const box=$('stage');box.innerHTML='<p class="tk">'+T.run+' '+S.run+' · '+esc(T.delivered.replace('{u}',S.a.unit))+'</p>';
  if(S.assumed.length){box.innerHTML+='<p class="tw">'+esc(T.assumedHead)+'</p>';S.assumed.forEach(q=>{const row=document.createElement('p');row.className='tas';row.textContent=q.s.label+': '+q.s.gate.ask+' '+T.assumedTail;row.append(btn(T.wrong,'',()=>{S.gates[q.s.id].push({a:'missed',run:S.run});S.log.unshift(T.run+' '+S.run+': '+q.s.label+' → '+T.wrongLog);row.querySelector('button').disabled=true;render()}));box.append(row)})}
  else box.innerHTML+='<p class="tw">'+esc(T.noAssumed)+'</p>';
  box.append(btn(T.next,'dark',()=>{S.run++;render();startRun()}));render()}
function btn(text,cls,fn){const b=document.createElement('button');b.className='tb '+cls;b.textContent=text;b.onclick=fn;return b}
function esc(s){return String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]))}
function render(){const rows=S.a.stages.filter(s=>s.gate).map(s=>{const r=S.gates[s.id],d=decide(S.rule,s.gate,r,S.run+(S.queue.length?0:1));
  const c=s.gate.kind==='consent'?'—':(r.length||S.rule==='adaptive'?Math.round(offChance(r)*100)+'%':'—');
  return '<tr><td>'+esc(s.label)+'<br><small>'+esc(s.gate.kind==='consent'?T.consentKind:T.tasteKind)+'</small></td><td>'+r.length+'</td><td>'+c+'</td><td>'+(d.ask?'<strong>'+T.willAsk+'</strong>':T.willSkip)+'</td></tr>'}).join('');
  $('know').innerHTML='<table><tr><th>'+T.gate+'</th><th>'+T.answers+'</th><th>'+T.chance+'</th><th>'+T.nextRun+'</th></tr>'+rows+'</table>'+
   (lessons().length?'<p class="tw">'+lessons().map(l=>esc(T.lesson.replace('{t}',label(l.t)).replace('{f}',label(l.f)).replace('{n}',l.n))).join('<br>')+'</p>':'<p class="tw">'+esc(T.noLessons)+'</p>')+
   '<p class="tlog">'+S.log.slice(0,8).map(esc).join('<br>')+'</p>'}
function auto(){const out=$('auto');out.textContent=T.running;setTimeout(()=>{const res={};['adaptive','streak3','always'].forEach(rule=>{let q=0,miss=0,units=0;
  for(let p=0;p<30;p++){const R=rng(1000+p);const gates=S.a.stages.filter(s=>s.gate);const truth={},rows={};gates.forEach(g=>{truth[g.id]=[0.04,0.1,0.25,0.5][Math.floor(R()*4)];rows[g.id]=[]});
    for(let run=1;run<=100;run++){units++;gates.forEach(g=>{if(R()<0.02)truth[g.id]=[0.04,0.1,0.25,0.5][Math.floor(R()*4)];const d=decide(rule,g.gate,rows[g.id],run),change=g.gate.kind==='consent'?R()<0.15:R()<truth[g.id];
      if(d.ask){q++;rows[g.id].push({a:change?'edit':'ok',run})}else if(change){miss++;if(R()<0.8)rows[g.id].push({a:'missed',run})}})}}
  res[rule]={q:q/units,m:miss/units}});
  out.innerHTML='<table><tr><th>'+T.rule+'</th><th>'+T.qPer+'</th><th>'+T.mPer+'</th></tr>'+[['adaptive',T.ruleAdaptive],['streak3',T.ruleStreak],['always',T.ruleAlways]].map(([k,n])=>'<tr'+(k==='adaptive'?' class="me"':'')+'><td>'+esc(n)+'</td><td>'+res[k].q.toFixed(2)+'</td><td>'+(res[k].m*100).toFixed(1)+'%</td></tr>').join('')+'</table><p class="tw">'+esc(T.autoNote)+'</p>'},30)}
{const h=decodeURIComponent(location.hash.slice(1));if(h&&D.apps[h])$('app').value=h}
$('app').onchange=()=>{history.replaceState(null,'','#'+$('app').value);reset()};$('rule').onchange=reset;$('go').onclick=auto;reset();
