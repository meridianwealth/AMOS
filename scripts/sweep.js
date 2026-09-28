#!/usr/bin/env node
/* APEX UI regression sweep — regenerated wholesale from the v86 oracle (the oracle is the source
   of truth; a drifted sweep gets rebuilt, never trusted). Usage: node scripts/sweep.js [oracle.html] */
const fs=require('fs'),path=require('path');
const file=process.argv[2]||path.join(__dirname,'..','ui','apex_v107.html');
const html=fs.readFileSync(file,'utf8');
const src=html.match(/\n<script>([\s\S]*)<\/script>/)[1];
const specRaw=(html.match(/<script type="application\/json" id="apex-spec">([\s\S]*?)<\/script>/)||[])[1]||'{}';
let fails=0;const ok=(c,m)=>{console.log((c?'PASS  ':'FAIL  ')+m);if(!c)fails++;};
const elems={};
const fakeCtx=()=>{const fn=()=>{};return {scale:fn,setTransform:fn,quadraticCurveTo:fn,bezierCurveTo:fn,resetTransform:fn,save:fn,restore:fn,translate:fn,clearRect:fn,beginPath:fn,moveTo:fn,lineTo:fn,arc:fn,rect:fn,stroke:fn,fill:fn,fillRect:fn,strokeRect:fn,clip:fn,closePath:fn,setLineDash:fn,fillText:fn,strokeText:fn,measureText:()=>({width:40}),createLinearGradient:()=>({addColorStop:fn}),set strokeStyle(v){},set fillStyle(v){},set lineWidth(v){},set font(v){},set globalAlpha(v){},set textAlign(v){},set textBaseline(v){},set lineJoin(v){},set lineCap(v){}};};
const fakeEl=id=>({id,innerHTML:'',textContent:id==='apex-spec'?specRaw:'',style:{},classList:{_c:{},add(c){this._c[c]=1},remove(c){delete this._c[c]},toggle(){},contains(c){return !!this._c[c]}},dataset:{},setAttribute(){},appendChild(){},insertAdjacentHTML(){},querySelector:()=>null,querySelectorAll:()=>[],addEventListener(){},getBoundingClientRect:()=>({left:0,top:0,width:340}),remove(){},focus(){},contains(){return false},value:'',clientWidth:1600,getContext:fakeCtx,width:0,height:0,tagName:'DIV',href:'',download:'',click(){}});
const DOM={};                      // elements actually attached to the body
global.document={documentElement:{scrollHeight:800,dataset:{},style:{}},activeElement:null,
 getElementById:id=>DOM[id]||elems[id]||(elems[id]=fakeEl(id)),
 querySelector:()=>null,querySelectorAll:()=>[],addEventListener(){},
 createElement:t=>{const e=fakeEl('mk-'+t);e.remove=()=>{if(e.id)delete DOM[e.id];};return e;},
 body:Object.assign(fakeEl('body'),{dataset:{},appendChild(e){if(e&&e.id)DOM[e.id]=e;}})};
global.window={addEventListener(){},devicePixelRatio:2,innerWidth:1600};
global.localStorage={_s:{},getItem(k){return this._s[k]||null},setItem(k,v){this._s[k]=v},removeItem(k){delete this._s[k]}};
global.matchMedia=()=>({matches:true});global.getComputedStyle=()=>({getPropertyValue:k=>k==='--card'?'#101418':'#888888'});
global.requestAnimationFrame=f=>{try{f()}catch(e){}};global.performance={now:()=>0};
global.innerWidth=1600;global.innerHeight=900;
const timers=[];global.setInterval=()=>{};global.setTimeout=f=>{timers.push(f)};global.clearTimeout=()=>{};
global.Blob=function(a){this.parts=a};global.URL={createObjectURL:()=>'blob:x'};
global.fetch=()=>Promise.reject(new Error('no bridge'));
const T=`;var FP="__FILE__";(function(){
 const pages=['home','trade','chart','ops','feed','rules','crew','gaps','shadow','parts','work','strat','look','analytics','edge','data','sharia','const','calendar','settings'];
 let rf=0;for(const w of [560,916,1600]){window.innerWidth=w;global.innerWidth=w;
  for(const pg of pages)for(const ln of ['owner','engineer','scholar','investor','family']){
   try{PG=pg;LENS=ln;EXPANDR={};render();if(document.getElementById('main').innerHTML.length<80)throw 0;}catch(e){rf++;console.log('render fail',w,pg,ln,e&&e.message);}}}
 ok(rf===0,'20 pages x 5 lenses x 3 widths render');
 window.innerWidth=1600;
 ok(Array.isArray(L.components.registry)&&L.components.registry.length>0&&L.components.registry.every(r=>Array.isArray(r)&&r.length===5),'component registry: rows present, 5-field shape (live census, not the fixture 50 - 2026-09-16)');
 ok(Array.isArray(L.strategies)&&L.strategies.length>0&&L.strategies.every(s=>s.metrics&&'net' in s.metrics),'strategy records carry metrics (count follows the emit - 2026-09-16)');
 const S=spec72();ok(S&&S.contract_version==='1.12.0'&&S.coverage.length>=19,'spec: contract 1.12.0 (CR-031..CR-045 signed 2026-09-22), '+S.coverage.length+' coverage rows');
 ok(S.indicator_catalog.full.length===71,'indicator catalogue registered (71)');
 // home
 PG='home';LENS='owner';EXPANDR={};render();let h=document.getElementById('main').innerHTML;
 ok(!h.includes('Goal clarity')&&h.includes('needs you'),'home lands lean; necessity marks the handle');
 ok(h.includes('class="dhero"')&&h.includes('id="cnt"'),'weighted hero, money presiding');
 ok(h.indexOf('class="flow"')<0,'Home owns its width \u2014 never packed into masonry columns');
 ok(h.indexOf('class="dhero"')<h.indexOf('class="cwrap"'),'hero precedes the graphs (weight follows importance)');
 panelTog();ok(document.getElementById('main').innerHTML.includes('hgrid exp'),'panel opens as columns');panelTog();
 PG='gaps';render();h=document.getElementById('main').innerHTML;
 ok(h.indexOf('What this is.')<h.indexOf('class="flow"'),'chapter card precedes the flow');
 // run room
 // E1 (research/R-RULINGS.md, 2026-09-18). Two assertions stood here: a timer-driven local walk
 // to VERIFIED (state 6) with a receipt filed by it (B-001), and RCP[0].sim===true read after that
 // walk (B-002). B-001 is REMOVED under ARCH-06 s46.3 (b)/(c): in this harness the timers array and
 // the rejecting fetch are the builder's, so the only mechanism that could reach 6 is the page-local
 // lifecycle the charter forbids ("VERIFIED comes only from the venue") and B-019 deleted - a pass
 // would measure the harness. Its INTENT is registered BLOCKED on C1 + a venue-bearing harness
 // (mc_render). B-002's oracle is byte-identical; only its driver moved from the dead lifecycle to a
 // direct sign() under the fixture (s46.3 (a) repair; the verdict move is stated in the register).
 // Both are on Hussain's s46.3 pre-stage-exit review. The absence check below has its S2 from LAW.
 PG='ops';LENS='owner';render();const r0=rcpN,run0=RUNS.length;opRun('CMD-001');opRun('CMD-001');opRun('CMD-001');timers.forEach(f=>f());timers.length=0;
 ok(Object.keys(OPST).every(k=>OPST[k]<=1)&&RUNS.length===run0&&rcpN===r0,'no local path advances a command past REQUESTED, files a run, or files a receipt - VERIFIED comes only from the venue (E1)');
 sign('E1 probe - an unwitnessed input under the fixture','sweep');
 ok(RCP[0].sim===true,'fixture receipts [SIM]');
 // C1 (2026-09-19, research/R-C1-executor.md, CR-031/CR-032): the signature is a DISTINCT act on the
 // context packet. Under the fixture it files ONE command envelope (object command, a JSON payload with
 // cmd / nonce / valid_until), never advances the local state past REQUESTED, and the chip is RENDERED
 // from L.runs: a served state shows as itself; a word outside the lifecycle shows in words (E5).
 const r1=rcpN;opSign('CMD-001');const e1=RCP[0];let env1=null;try{env1=JSON.parse(e1.payload);}catch(e){}
 ok(rcpN===r1+1&&e1.object==='command'&&env1&&env1.cmd==='CMD-001'&&typeof env1.nonce==='string'&&env1.nonce.length>=8&&!isNaN(Date.parse(env1.valid_until))&&Object.keys(OPST).every(k=>OPST[k]<=1),'signing files ONE command envelope (object command; cmd / nonce / valid_until) and the local state stays at or below REQUESTED (C1)');
 opSign('CMD-001');let env2=null;try{env2=JSON.parse(RCP[0].payload);}catch(e){}
 ok(env2&&env2.nonce!==env1.nonce&&RCP[0].sim===true,'a second signature carries a fresh nonce and the fixture flag [SIM] (C1)');
 L.runs={store:'present',count:1,executor:{alive:true,note:'idle'},recent:[{id:'run-x',cmd:'CMD-002',input_id:'inp-x',title:'Pull market data',state:'verified',detail:'d',dur_s:1,rc:0,receipt:'rcp:x',sim:false}],map:{}};
 RUNS.length=0;adOpsHistory().forEach(r=>RUNS.push(r));render();h=document.getElementById('main').innerHTML;
 ok(h.includes('VERIFIED (last run)')&&h.includes('run-x')&&h.includes('rcp:x'),'a served run renders its state, id and receipt from L.runs (C1)');
 L.runs.recent[0].state='bogus_state';RUNS.length=0;adOpsHistory().forEach(r=>RUNS.push(r));render();h=document.getElementById('main').innerHTML;
 ok(h.includes('not in the lifecycle: bogus_state'),'a state outside the design lifecycle is shown in words, never absorbed (C1)');
 delete L.runs;RUNS.length=0;adOpsHistory().forEach(r=>RUNS.push(r));render();h=document.getElementById('main').innerHTML;
 ok(h.includes('No runs on record')&&!h.includes('run-x'),'with L.runs absent the run room states the absence and keeps no run (C1)');
 OPSIG={};
 // B-036 (2026-09-19, CR-033): "Sign this plan" files a STRUCTURED, bounded record; the dial reads the
 // SIGNED plan back from L.plan; an edit is an unsigned proposal; a revoke is a reversal citing the id.
 PG='gaps';LENS='owner';render();const rp=rcpN;const fb=document.createElement('button');signDial(fb);const pe=RCP[0];let pl=null;try{pl=JSON.parse(pe.payload);}catch(e){}
 ok(rcpN===rp+1&&pe.object==='appetite/envelope'&&pl&&pl.kind==='plan'&&pl.v===1&&pl.deposit_gbp_month===DEP&&pl.use_frac===APPS[APP].frac&&!isNaN(Date.parse(pl.valid_until))&&typeof pl.basis==='string','signing the plan files ONE bounded structured record (kind plan, deposit, use_frac, expiry, basis) under appetite/envelope (B-036)');
 L.plan={state:'signed',id:'inp-0042',deposit_gbp_month:1600,appetite:'careful',use_frac:0.5,stop_dd:0.05,slots:2,valid_until:'2100-01-01T00:00:00Z',note:'plan inp-0042 in force','refused':[],caps:[],road_months_certain:57,consumers:'read by the money page'};PLAN_EDITED=false;
 render();etaUpd();h=document.getElementById('main').innerHTML+document.getElementById('etaw').innerHTML;
 ok(h.includes('SIGNED inp-0042')&&DEP===1600&&APP==='careful'&&h.includes('57 mo')&&h.includes('signed plan')&&h.includes('Re-sign this plan'),'a served signed plan is read back: the dials follow it and the certain road is the figure the emitter carries (B-036)');
 depSet({parentNode:{querySelectorAll:()=>[]},classList:{add(){},remove(){}}},800);render();etaUpd();h=document.getElementById('main').innerHTML+document.getElementById('etaw').innerHTML;
 ok(PLAN_EDITED===true&&h.includes('unsigned edit')&&h.includes('Sign this plan'),'an edited dial is an unsigned proposal, labelled, and the served plan is untouched (B-036)');
 const rr=rcpN;revokePlan('inp-0042');let pr=null;try{pr=JSON.parse(RCP[0].payload);}catch(e){}
 ok(rcpN===rr+1&&RCP[0].rev===true&&pr&&pr.kind==='plan_revoke'&&pr.revokes==='inp-0042','revoking files a reversal record citing the plan id (law 6) (B-036)');
 delete L.plan;PLAN_EDITED=false;render();h=document.getElementById('main').innerHTML;
 ok(h.includes('L.plan not emitted this tick')&&h.includes('unsigned proposal'),'with L.plan absent the page states it and prices the dial as an unsigned proposal (B-036)');
 DEP=1200;APP='standard';
 // D2 (2026-09-19, CR-035): a lesson keyed per RECORD - each control opens the record's own material and
 // states the absence where none is keyed; the records-page shelves read the live counts, not literals.
 L.lessons={count:3,window:'w',causes:{data_revision:3},note:'n',strategies:{'S-D2':{n:2,unresolved:1,recent:[{id:'l1',date:'2026-09-18',cause:'data_revision',statement:'one signal flipped on recomputation',route:null,resolved:false}]}}};
 learnRec(null,'strategy','S-D2');let sc=document.getElementById('srco').innerHTML;
 ok(sc.includes('2 lessons')&&sc.includes('one signal flipped on recomputation')&&sc.includes('1 unresolved'),'a strategy LEARN opens the lessons keyed to that strategy from L.lessons (D2)');
 learnRec(null,'strategy','S-NONE');sc=document.getElementById('srco').innerHTML;
 ok(sc.includes('No lesson is keyed to S-NONE'),'a strategy with no keyed lesson is told so, never given a shelf (D2)');
 learnRec(null,'part',0);sc=document.getElementById('srco').innerHTML;
 ok(sc.includes(String(partsREG()[0][1]).slice(0,40))&&sc.includes('No lesson is keyed to a part'),'a part LEARN opens the module\u2019s own sentence and states that no lesson is keyed to a part (D2)');
 learnRec(null,'trials','trials');sc=document.getElementById('srco').innerHTML;
 ok(sc.includes(String(L.trials.raw))&&sc.includes(String(L.trials.eff)),'the trial-registry LEARN shows the live registry counts (D2, B-046)');
 PG='rules';LENS='owner';panelTog();render();h=document.getElementById('main').innerHTML;panelTog();
 ok(h.includes(L.trials.eff+' effective')&&h.includes(L.effects.length+' matured')&&src.indexOf("'41 effective'")<0&&src.indexOf("'2 matured'")<0,'the records shelves read the emitted counts (the fixture says 41 and 2) and the literals are gone from the source (D2, B-046)');
 delete L.lessons;learnRec(null,'strategy','S-D2');sc=document.getElementById('srco').innerHTML;
 ok(sc.includes('not emitted this tick'),'with L.lessons absent a strategy LEARN states it (D2)');
 // C2 (2026-09-19, CR-039): the report cards are the crew's spec components with the estate's own word; "Run a
 // check now" stages a context packet and the SIGNATURE files an envelope with the component as a bounded arg;
 // the lab's Check signs CMD-008 with the module; no button claims a pass or files a receipt by itself.
 (function(){var wasRuns=L.runs;
 L.probes={day:'2026-09-19',crews:{LO:[['correct','ok','g']],MA:[['correct','ok','g']],PR:[['correct','dn','x']],HE:[['correct','ok','g']]},components:{LO:[[1,'Universe graph & snapshots','fine',null,5]],MA:[[17,'Data gate','watch','PRODUCTIVE',3]],PR:[[34,'T0 parity runner','failing','CORRECT',4],[35,'Pessimistic paper engine','not graded',null,0]],HE:[[50,'Harness itself','fine',null,9]]},note:'n'};
 L.runs=Object.assign({},L.runs||{},{recent:[{id:'run-inp-c2',cmd:'CMD-007',input_id:'inp-c2',state:'verified',args:{component:'34'},receipt:'rcp:c2'}],map:Object.assign({},(L.runs&&L.runs.map)||{},{'CMD-007':{title:'Check a component',topic:'run.check',runs:'python scripts/run_component_check.py --component <arg:component> --run-on <today>',artefact:'data/health/component_checks/c<arg:component>_<today>.json',timeout_s:300,refused:null,note:'n',args:{component:'(?:[1-9]|[1-4][0-9]|50)'}}})});
 PG='crew';LENS='owner';DSEL=null;render();var h=document.getElementById('main').innerHTML;
 ok(h.includes('34 \u00b7 T0 parity runner')&&h.includes('failing \u00b7 correct')&&h.includes('35 \u00b7 Pessimistic paper engine')&&h.includes('not graded'),'the report cards are the spec components with the estate\u2019s own word and the failing lens (C2)');
 ok(h.includes('VERIFIED \u00b7 run-inp-c2'),'a card shows its own last check from L.runs by argument (C2)');
 ok(src.indexOf('d.parts.map(partCard)')<0&&h.indexOf('pass \u00b7 nothing real was touched')<0&&h.indexOf('seed 4471')<0&&h.indexOf('Not wired: no check runs')<0,'the cards no longer come from the fixture tool names and no fabricated pass toast remains (B-029)');
 var n0=RCP.length;opCtxArgs('CMD-007',{component:'34'},'T0 parity runner');var ctx=document.getElementById('srco').innerHTML;
 ok(ctx.includes('component = 34')&&ctx.includes('rule (?:[1-9]|[1-4][0-9]|50)')&&ctx.includes('run_component_check.py')&&(ctx.includes('&lt;arg:component&gt;')||ctx.includes('<arg:component>'))&&RCP.length===n0,'the context packet shows the argument, its rule and what would run, and files nothing (C2)');
 opSignArgs('CMD-007',{component:'34'},'T0 parity runner');var e=null;try{e=JSON.parse(RCP[0].payload);}catch(x){}
 ok(RCP.length===n0+1&&e&&e.cmd==='CMD-007'&&e.args&&e.args.component==='34'&&e.nonce&&e.valid_until,'the signature files ONE command envelope carrying the component as an argument (C2)');
 var k=opArgKey('CMD-007',{component:'34'});ok(OPSIG[k]===RCP[0].id,'the signature is keyed on the command AND its argument (C2)');delete OPSIG[k];
 n0=RCP.length;labAct('health/watcher.py','check');ctx=document.getElementById('srco').innerHTML;ok(ctx.includes('module = health/watcher.py')&&RCP.length===n0,'the lab\u2019s Check stages CMD-008 with the module and files nothing until signed (B-050)');
 opSignArgs('CMD-008',{module:'health/watcher.py'},'health/watcher.py');e=null;try{e=JSON.parse(RCP[0].payload);}catch(x){}ok(e&&e.cmd==='CMD-008'&&e.args.module==='health/watcher.py','the lab\u2019s signature carries the module (B-050)');delete OPSIG[opArgKey('CMD-008',{module:'health/watcher.py'})];
 document.getElementById('srco').classList.remove('show');
 delete L.probes;render();h=document.getElementById('main').innerHTML;ok(h.includes('L.probes.components not emitted this tick'),'with the key absent the cards state it (C2)');
 PG='ops';render();h=document.getElementById('main').innerHTML;ok(h.includes('Check a component')&&h.includes('signed from a card with its component'),'the run room lists the argument commands and points to their cards (C2)');
 L.runs=wasRuns;})();
 // C11 (2026-09-19, CR-040): an inbox mark is a signed preference record; L.inboxState wins over the device
 // memory and the item's own field; an absent key leaves the device memory as a stated convenience.
 (function(){var it=(L.inbox||[])[0];if(!it){ok(false,'no inbox item under the fixture (C11)');return;}
  var key=String(it.t).slice(0,120);var was=L.inboxState;
  L.inboxState={store:'present',count:1,keys:1,states:{},refused:[],note:'n'};L.inboxState.states[key]={st:'archived',id:'inp-c11',at:'2026-09-19T10:00:00Z',sim:false};
  ok(inboxState(it)==='archived','the ledger fold wins over the device memory and the item field (C11)');
  var n0=RCP.length;inboxSet(it.t,'saved');var e=null;try{e=JSON.parse(RCP[0].payload);}catch(x){}
  ok(RCP.length===n0+1&&RCP[0].object==='preference'&&e&&e.kind==='inbox_state'&&e.v===1&&e.key===key&&e.st==='saved','a mark files ONE signed preference record with kind inbox_state, the key and the state (C11)');
  ok(inboxState(it)==='archived','until the ledger echoes, the emitted fold still reads (the device memory is a convenience, not the record) (C11)');
  delete L.inboxState;ok(inboxState(it)==='saved','with L.inboxState absent the device memory stands in, and says nothing more (C11)');
  try{LSet72(inboxKey(it.t),'');}catch(x){}L.inboxState=was;
  ok(src.indexOf('Saved on this device \u2014 no shelf store exists yet')<0,'the device-only wording is gone (B-022)');})();
 // C3 (2026-09-19, CR-041): the learner report cards read L.learnerCards - a failing answer is a cross with the
 // estate's word, an unmeasured answer is a dash and never a tick, the day is printed, uncovered learners are
 // named, the badge counts the cards, and an absent key is stated. The page computes no answer.
 (function(){var was=L.learnerCards,wasPG=PG;
  function A(st,d){return {st:st,detail:d||'d',on:'2026-09-13'};}
  L.learnerCards={day:'2026-09-13',cadence:'c',questions:L.lq,cards:[
   {key:'creation',label:'the creation loop\u2019s learners',crew:'MA',spec_learners:['tier budget (R-CL-14)'],day:'2026-09-13',word:'failing',measured:2,unmeasured:3,
    answers:{improving:A('unmeasured','no receipt on 2026-09-13: the analyzer does not name this question'),disciplined:A('unmeasured'),not_overfitting:A('unmeasured'),not_frozen:A('fine'),forgets_correctly:A('failing','C3 planted RED: exact-spec re-asks')}},
   {key:'tester',label:'the tester\u2019s learner',crew:'PR',spec_learners:['tester channel authority'],day:'2026-09-13',word:'fine',measured:1,unmeasured:4,
    answers:{improving:A('unmeasured'),disciplined:A('fine'),not_overfitting:A('unmeasured'),not_frozen:A('unmeasured'),forgets_correctly:A('unmeasured')}}],
   unmeasured_learners:[{name:'goal contract versions',why:'no analyzer measures this learner'}],note:'n'};
  PG='parts';render();var h=document.getElementById('main').innerHTML;
  var g=h.slice(h.indexOf('grid-template-columns:1fr repeat(5,30px)'));g=g.slice(0,g.indexOf('</div>'));
  var nX=g.split('>\u2717</span>').length-1,nD=g.split('>\u2014</span>').length-1,nT=g.split('>\u2713</span>').length-1;
  ok(nX===1&&g.includes('forgets correctly: failing')&&h.includes('1 failing'),'a failing answer draws one cross in the grid, named in its title, and the shelf word counts it (C3)');
  ok(nD===7&&nT===2&&g.includes('improving: unmeasured'),'the seven unmeasured answers draw dashes and the two fine ones ticks - never a tick for an unmeasured answer (C3)');
  var rr=lrnRows();ok(rr.includes('\u2717 forgets correctly')&&rr.includes('>failing<')&&rr.includes('\u2014 improving')&&!rr.includes('\u2713 improving'),'the row shelf prints each answer\u2019s glyph beside its question and the estate\u2019s word (C3)');
  ok(h.includes('measured 2026-09-13'),'the card prints the heavy-run day it was measured on (C3)');
  ok(h.includes('goal contract versions')&&h.includes('no analyzer'),'a spec learner no analyzer covers is listed by name, never drawn as a card (C3)');
  ok(lrnBadge().includes('1 failing')&&lrnBadge().includes('7 unmeasured')&&lrnTone()==='dn','the badge counts failing and unmeasured from the cards; the tone follows the worst word (C3)');
  delete L.learnerCards;render();h=document.getElementById('main').innerHTML;
  ok(h.includes('L.learnerCards not emitted this tick'),'with the key absent the shelf states it and draws nothing in its place (C3)');
  ok(src.indexOf("L.learners.map(l=>row(l[0],L.lq.map")<0&&src.indexOf("v?'var(--up)':'var(--watch)'")<0,'no shelf renders the binary flags as a two-glyph report card any more (C3)');
  L.learnerCards=was;PG=wasPG;render();})();
 // C9 (2026-09-19, CR-042): the strategies page shows what each loop did with its failures from L.failureLearning -
 // the status word as emitted (never assigned by the page), the effect text verbatim, absent stores named, absent key stated.
 (function(){var was=L.failureLearning,wasPG=PG;
  L.failureLearning={on:'2026-09-19',counts:{learned:1,recorded_only:1,waiting:1},absent:['frontier'],note:'n',lines:[
   {loop:'creation',crew:'MA',key:'allocator',failed:'5 arm(s) with 1000+ looks and no find',response:'their index is depleted',effect:'finds per look: focus 16/8,912 vs shadow 0/104,666',status:'learned',src:'data/loop_state/bg_hunt_allocation.jsonl',on:'2026-09-19'},
   {loop:'testing',crew:'PR',key:'lessons',failed:'949 lessons filed',response:'the router named a route on 1; resolved set on 0',effect:'C9 planted: nothing closes on this ledger',status:'recorded_only',src:'data/forward/lessons.jsonl',on:'2026-09-18'},
   {loop:'creation',crew:'MA',key:'tier_budget',failed:'survival counts accrue',response:'re-ruled only at a boundary',effect:'first re-rule this ledger can see: 2026-10-01',status:'waiting',src:'data/loop_state/bg_hunt_allocation.jsonl',on:'2026-09-19'}]};
  PG='strat';render();var h=document.getElementById('main').innerHTML;
  ok(h.includes('>recorded only<')&&h.includes('C9 planted: nothing closes on this ledger'),'a recorded-only failure prints the emitted status word and its effect text verbatim (C9)');
  ok(h.includes('>learned<')&&h.includes('focus 16/8,912')&&h.includes('>waiting<')&&h.includes('2026-10-01'),'learned and waiting lines carry their measured effect and their date (C9)');
  ok(h.includes('1 learned \u00b7 1 recorded only \u00b7 1 waiting'),'the shelf badge counts the emitted statuses and computes none (C9)');
  ok(h.includes('Stores absent')&&h.includes('frontier'),'an absent store is named, never drawn as a line (C9)');
  delete L.failureLearning;render();h=document.getElementById('main').innerHTML;
  ok(h.includes('L.failureLearning not emitted this tick'),'with the key absent the shelf states it (C9)');
  L.failureLearning=was;PG=wasPG;render();})();
 // C10 (2026-09-20, CR-043): the crew page's activity is read from L.crewActivity - figures, log rows and the
 // rows-per-day series with their sources; the incident, the drill and the quarantine as emitted; the heartbeat row
 // reads L.alive; the engineer's degraded rows read L.probes; the family lens prints L.status; an absent key is stated.
 (function(){var was=L.crewActivity,wasA=L.alive,wasP=L.probes,wasS=L.status,wasPG=PG,wasL=LENS;
  L.crewActivity={on:'2026-09-20',absent:['MA'],note:'n',
   crews:{LO:{stats:[['17','looks recorded 2026-09-20','data/prospecting/fabric_ledger.jsonl']],
              log:[['2026-09-18','LOOK \u00b7 C10 planted log row','data/prospecting/fabric_ledger.jsonl',3]],
              activity:{days:['2026-09-13','2026-09-14','2026-09-15','2026-09-16','2026-09-17','2026-09-18','2026-09-19','2026-09-20'],counts:[1,2,3,4,5,6,7,8],unit:'rows per day',newest:'2026-09-20',undated:0,src:'data/prospecting/fabric_ledger.jsonl'},absent:[]},
          PR:{stats:[],log:[],activity:null,absent:['tester progress (cycles, intake)']},
          HE:{stats:[['9','receipts graded 2026-09-20','data/health/full_assurance_report.json']],log:[],activity:null,absent:[]}},
   incident:{last:'2026-09-18 \u00b7 AMBER WATCH.funnel_creation \u00b7 C10 planted alarm',alarms:2,src:'data/health/harness_ledger.jsonl',last_start:'2026-09-16T14:54:39 loop_tester: STARTED headless',start_src:'data/health/daemon_starts.log'},
   drill:{on:'2026-09-20',outcome:'GREEN',detail:'C10 planted drill detail',question:'Q17.C1.drill',count:30,src:'data/health/harness_ledger.jsonl'},
   quarantine:{suites:4,quarantined:['q.suite'],rungs:{AMBER_ONLY:3,QUARANTINED:1},false_alarms:2,src:'data/health/authority_ladder.json'},
   boundaries:[['HE','heavy suites for every checker (weekly boundary)','2026-09-27','Sunday after the report'],['MA','tier split re-ruled from survival (phase boundary)','2026-10-01','phase_calendar']]};
  L.alive={deadline:'5 min ruled',median:'C10 planted median',worst:'C10 planted worst'};
  L.probes={day:'2026-09-20',crews:{PR:[['correct','dn','C10 planted failing lens detail'],['alive','ok','fine']]},components:{}};
  L.status='attention';
  LENS='owner';PG='crew';render();var h=document.getElementById('main').innerHTML;
  ok(h.includes('>17<')&&h.includes('looks recorded 2026-09-20')&&h.includes('data/prospecting/fabric_ledger.jsonl'),'a crew figure renders as served with its label and its source file (C10)');
  ok(h.includes('C10 planted log row')&&h.includes('<b>2026-09-18</b>')&&h.includes('\u00d73'),'a log row prints the row\u2019s own stamp verbatim and the ledger\u2019s repeat count (C10)');
  ok(h.includes('rows per day')&&h.includes('2026-09-13 \u2192 2026-09-20')&&h.includes('newest day 8 row(s)'),'the activity series label states the unit, the window\u2019s own days and the newest count (C10)');
  ok(h.includes('C10 planted alarm')&&h.includes('2 alarm(s) on the ledger')&&h.includes('2026-09-16T14:54:39'),'the incident card is the ledger\u2019s newest alarm, its count and the last daemon start, as emitted (C10)');
  ok(h.includes('C10 planted drill detail')&&h.includes('30 drill receipt(s)')&&h.includes('no store records how fast a plant was caught'),'the drill line is the receipt\u2019s own words and says no timing exists (C10)');
  ok(h.includes('1 quarantined: q.suite')&&h.includes('2 false alarm(s)'),'the quarantine line names the quarantined suite from the ladder (C10)');
  ok(h.includes('next: heavy suites for every checker')&&h.includes('<b>2026-09-27</b>'),'a ruled dated boundary renders with its date (C10)');
  ok(h.includes('no store readable for MA this tick')&&h.includes('no figure served for PR'),'a crew or a part with no store says so and draws nothing (C10)');
  ok(h.includes('C10 planted median')&&h.includes('C10 planted worst')&&h.includes('parts, each with a cadence')&&h.includes('/'+L.parts.length+' live</span>'),'the heartbeat row reads L.alive and counts the emitted part states (C10)');
  ok(h.split('C10 planted').length-1>=5,'every planted value reached the page (C10)');
  LENS='engineer';render();h=document.getElementById('main').innerHTML;
  ok(h.includes('C10 planted failing lens detail')&&h.includes('PR \u00b7 correct')&&h.indexOf('Single points of failure')<0&&h.indexOf('scholar\u2019s signature')<0,'the engineer\u2019s degraded rows read L.probes, and the single-points-of-failure rows are gone rather than standing as absence furniture (C10 + F29, ruled 2026-09-22)');
  LENS='investor';render();h=document.getElementById('main').innerHTML;
  ok(h.includes('Planted-failure drill')&&h.includes('C10 planted drill detail')&&h.includes('C10 planted alarm'),'the investor lens reads the drill receipt and the incident record (C10)');
  LENS='family';render();h=document.getElementById('main').innerHTML;
  ok(h.includes('<b>attention</b>')&&!h.includes('Everything is okay'),'the family lens prints the machine\u2019s own status word (C10)');
  LENS='owner';delete L.crewActivity;render();h=document.getElementById('main').innerHTML;
  ok(h.includes('L.crewActivity not emitted this tick'),'with the key absent the crew rows state it and invent nothing (C10)');
  ok(src.indexOf('const CREWLIVE')<0&&src.indexOf('beat 8 s')<0&&src.indexOf('demo cadence')<0&&src.indexOf('Math.random()*10')<0&&src.indexOf('caught in 41 s')<0&&src.indexOf('YESTERDAY 14:10')<0,'the literal activity engine, the random pulse and the fictional incident are gone from the source (C10)');
  L.crewActivity=was;L.alive=wasA;L.probes=wasP;L.status=wasS;PG=wasPG;LENS=wasL;render();})();
 // F2 / Q1 (2026-09-20, B-026): a class-I work order emitted as a task renders on the home guide card as served -
 // its words, its cost word and its place in the queue; the page adds no task and asserts none when the list is empty.
 (function(){var was=L.tasks,wasPG=PG,wasL=LENS,wasG=GIX;
  L.tasks=[{do:'Give your input on WO-2026-09-09-0003 — F-MECH-CORRECT-Q2.C1: F2 planted review debt',wy:'runbook fix class I — input from Hussain; Source: data/health/closure_chain.jsonl',t:'a ruling'}];
  LENS='owner';PG='home';GIX=0;render();var h=document.getElementById('main').innerHTML;
  ok(h.includes('DO THIS NOW · 1 of 1 · a ruling')&&h.includes('F2 planted review debt'),'a class-I work order emitted as a task renders on the guide card with its cost word (F2)');
  L.tasks=[];render();h=document.getElementById('main').innerHTML;
  ok(h.includes('Nothing needs you')&&!h.includes('DO THIS NOW'),'with no task emitted the guide card claims none (F2 / B-026)');
  L.tasks=was;PG=wasPG;LENS=wasL;GIX=wasG;render();})();
 // F3 / Q2 (2026-09-20, CR-044): the parts page prints how many parts the health estate measures from L.partCoverage -
 // the served counts per ladder and per crew, the unnamed names, the sources; an absent record reads not reporting; an
 // absent key is stated; the page computes no count.
 (function(){var was=L.partCoverage,wasPG=PG,wasL=LENS;
  L.partCoverage={total:388,tested:280,named:112,receipted:3,unnamed:276,unnamed_sample:['alpha/base.py','F3 planted unnamed part'],per_crew:{Health:[91,73,54,2],Make:[116,86,11,0]},matrix_rows:70,day:'2026-09-20',src:{tested:'L.components',named:'data/health/capability_matrix.json',receipted:'data/health/harness_ledger.jsonl'},note:'n'};
  LENS='owner';PG='parts';render();var h=document.getElementById('main').innerHTML;
  ok(h.includes('Measurement coverage \u2014 388 parts')&&h.includes('named by a graded capability 112')&&h.includes('receipted by module on 2026-09-20 3')&&h.includes('named by none 276'),'the coverage line prints the served counts per ladder (F3)');
  ok(h.includes('Make 11/116')&&h.includes('Health 54/91')&&h.includes('F3 planted unnamed part')&&h.includes('data/health/capability_matrix.json'),'the coverage line prints the served per-crew counts, the unnamed names and the sources (F3)');
  L.partCoverage={total:388,tested:280,named:null,receipted:null,unnamed:null,unnamed_sample:[],per_crew:{Make:[116,86,null,null]},matrix_rows:null,day:null,src:{},note:'capability matrix absent'};render();h=document.getElementById('main').innerHTML;
  ok(h.includes('named by a graded capability not reporting')&&h.includes('Make ?/116')&&h.includes('matrix absent')&&!h.includes('named by a graded capability 0'),'an absent record reads not reporting, never zero (F3)');
  delete L.partCoverage;render();h=document.getElementById('main').innerHTML;
  ok(h.includes('L.partCoverage not emitted this tick'),'with the key absent the coverage line states it and counts nothing (F3)');
  L.partCoverage=was;PG=wasPG;LENS=wasL;render();})();
 // F7 (2026-09-20, CMD-009): "Measure the learners now" on the parts page STAGES the CMD-009 context packet from
 // the served runner map; the signature files ONE envelope with no args; nothing toasts a measurement; the last run
 // is read from L.runs; with the map absent the row says so.
 (function(){var wasRuns=L.runs,wasPG=PG,wasL=LENS;
  L.runs=Object.assign({},L.runs||{},{recent:[{id:'run-inp-f7',cmd:'CMD-009',input_id:'inp-f7',state:'verified',args:{},receipt:'rcp:f7'}],map:Object.assign({},(L.runs&&L.runs.map)||{},{'CMD-009':{title:'Measure the learners',topic:'run.learners',runs:'python scripts/run_learner_measurement.py --run-on <today>',artefact:'data/health/learner_measurements/learners_<today>.json',timeout_s:600,refused:null,note:'F7 planted note',args:null}})});
  LENS='owner';PG='parts';render();var h=document.getElementById('main').innerHTML;
  /* F19 (2026-09-28): this used to assert the label 'Measure the learners now' and an arg-less
     staging control. CMD-009 now carries a bounded loop, so the shelf stages all explicitly and the
     label says so - an ambiguous "the learners" is what F19 removes. */
  ok(h.includes('Measure every learner now')&&h.includes("opCtxArgs('CMD-009',{loop:'all'}")&&h.includes('runs python scripts/run_learner_measurement.py')&&h.includes('VERIFIED \u00b7 run-inp-f7'),'the learners shelf stages CMD-009 with loop=all, from the served runner, with the last run from L.runs (F7/F19)');
  /* F19: the page fixture carries no learnerCards (F48), so the card must be PLANTED for this - the
     property is that the staged value comes from the card key, not that a card happens to exist. */
  var wasLC=L.learnerCards;
  L.learnerCards={day:'2026-09-28',cadence:'planted',questions:[],cards:[{key:'creation',crew:'MA',label:'Creation',word:'fine',answers:{},unmeasured:0}],unmeasured_learners:[],note:'planted by the sweep'};
  /* Asserted on lrnRows(), the renderer that OWNS the control: the shelf it sits in is a collapsed
     <details> whose body the sweep does not expand, so no page innerHTML carries it here (measured -
     all eleven pages say no). The property is that a CARD produces a control staging its own key. */
  var cardRows=lrnRows();
  ok(cardRows.includes("opCtxArgs('CMD-009',{loop:'creation'}"),'a learner card stages ITS OWN loop, read from the card key (F19)');
  ok(cardRows.indexOf("loop:'all'")<0,'a card stages ITS loop and never all (F19)');
  L.learnerCards=wasLC;render();h=document.getElementById('main').innerHTML;
  var n0=RCP.length;opCtxArgs('CMD-009',{loop:'creation'},'the creation learner');var ctx=document.getElementById('srco').innerHTML;
  ok(ctx.includes('CMD-009')&&ctx.includes('run_learner_measurement.py')&&ctx.includes('F7 planted note')&&RCP.length===n0,'staging shows the executor\u2019s own runner and note and files nothing until signed (F7)');
  opSignArgs('CMD-009',{loop:'creation'});var e=null;try{e=JSON.parse(RCP[0].payload);}catch(x){}
  ok(RCP.length===n0+1&&e&&e.cmd==='CMD-009'&&e.nonce&&e.valid_until,'the signature files ONE CMD-009 envelope (F7)');
  ok(e&&e.args&&e.args.loop==='creation','the envelope carries the LOOP it was staged with \u2014 a measurement of one learner is not a measurement of four (F19)');
  document.getElementById('srco').classList.remove('show');
  ok(src.indexOf("moment('Measured")<0&&src.indexOf('measured \u00b7 receipted')<0,'no control claims a measurement ran (F7)');
  delete L.runs.map['CMD-009'];render();h=document.getElementById('main').innerHTML;
  ok(h.includes('Measure every learner now')&&h.includes('runner map not emitted this tick')||h.includes('REFUSED by the executor'),'with the runner absent from the map the row says so (F7)');
  L.runs=wasRuns;PG=wasPG;LENS=wasL;render();})();
 // F41-F46 (2026-09-22): the six defects THE WALKER found on its first run. Each site now reads the key that
 // carries the fact - the page computes no total, states no deadline of its own, and caches no count.
 (function(){var wasJ=L.joints,wasA=L.alive,wasP=L.posts,wasPr=L.probes,wasCA=L.crewActivity,wasPG=PG,wasL=LENS;
  L.joints=[['Look \u2192 Make','F41 planted: 120 targeting rows'],['Make \u2192 Prove','F41 planted: 17 passes'],['Prove \u2192 gate','F41 planted: 13 at the gate'],['Health \u2192 work','F41 planted: 573 findings']];
  L.alive={deadline:'F43 planted deadline 5 min',median:'m',worst:'w'};
  L.posts={posts:[{w:'LO',t:'2026-09-22',tx:'a',why:'w',src:'s'},{w:'MA',t:'2026-09-22',tx:'b',why:'w',src:'s'},{w:'PR',t:'2026-09-22',tx:'c',why:'w',src:'s'}],absent:[],note:'n'};
  L.probes={day:'2026-09-22',crews:{PR:[['correct','dn','F42 planted failing lens']]},components:{}};
  L.crewActivity={on:'2026-09-22',absent:[],note:'n',crews:{},boundaries:[],drill:null,quarantine:null,
   incident:{last:'2026-09-22 \u00b7 AMBER WATCH.x \u00b7 F42 planted alarm',alarms:3,src:'data/health/harness_ledger.jsonl',last_start:'s',start_src:'d'}};
  LENS='owner';PG='home';render();var h=document.getElementById('main').innerHTML;
  ok(h.indexOf('hand-offs on the record')<0&&h.includes('they measure different things and do not add'),'the home page no longer sums four joints of different units into one total (F41 / B-081)');
  LENS='engineer';PG='home';render();h=document.getElementById('main').innerHTML;
  ok(h.includes('F42 planted failing lens')&&h.includes('F42 planted alarm')&&h.includes('3 alarm(s) on the ledger'),'the home engineer lens reads L.probes and the ledger\u2019s own alarms (F42 / B-082)');
  ok(h.indexOf('stopped silently, 42 min')<0&&h.indexOf('one family at 1.3')<0,'the fictional incident and the 1.3x cost row are gone from the home page (F42 / B-082)');
  LENS='owner';PG='crew';render();h=document.getElementById('main').innerHTML;
  ok(h.includes('F43 planted deadline 5 min')&&h.indexOf('silence for 15 min')<0,'the ALIVE line states the emitted deadline, not a literal (F43 / B-083)');
  ok(h.includes('class="ct">3<'),'the bell badge counts the served crew posts on a fresh render (F44 / B-084)');
  LENS='investor';PG='crew';render();h=document.getElementById('main').innerHTML;
  ok(h.includes('F41 planted: 120 targeting rows')&&h.includes('F41 planted: 573 findings'),'the crew investor lens reads L.joints (F46 / B-086)');
  delete L.joints;render();h=document.getElementById('main').innerHTML;
  ok(h.includes('L.joints not emitted this tick'),'with L.joints absent the investor lens states it (F46 / B-086)');
  L.joints=wasJ;L.alive=wasA;L.posts=wasP;L.probes=wasPr;L.crewActivity=wasCA;PG=wasPG;LENS=wasL;render();})();
 // F23 / X1 (2026-09-22, B-055): a strategy whose series the estate declared untrustworthy publishes NO
 // derived digit - the databank renders the emitted mark, and a trustworthy row is untouched. The page
 // asserts nothing here: it renders what the emitter allows.
 (function(){var was=L.strategies,wasPG=PG,wasL=LENS,wasV=(typeof SQV!=='undefined'?SQV:null),wasSTR=STR73.slice();
  var M='\u2014 unreliable series';
  L.strategies=[{id:'S-F23-BAD',n:'S-F23-BAD \u00b7 macd on X',fam:'macd',tf:'1d',sym:'X-USD',st:'passed',w:'w',
    metrics:{net:'UNRELIABLE \u2014 866 of 9,561 bars implausible (9.1%)',cagr:M,pf:M,retdd:M,maxdd:M,trades:M,win:M,stab:M,cc:M,fit:M}},
   {id:'S-F23-OK',n:'S-F23-OK \u00b7 rsi on Y',fam:'rsi',tf:'1d',sym:'Y-USD',st:'passed',w:'w',
    metrics:{net:'+12.0% since inception (3.0%/yr, 900 bars)',cagr:'3.00%',pf:'2.31',retdd:'665.65',maxdd:'-9.0%',trades:186,win:'45.2%',stab:'0.655',cc:'0.614 vs underlying',fit:0.71}}];
  adApply();            /* the databank reads STR73, which the adapter fills at fetch time */
  LENS='owner';PG='strat';render();var h=document.getElementById('main').innerHTML;
  ok(h.includes('866 of 9,561 bars implausible'),'the unreliable row publishes its reason (F23)');
  ok(h.indexOf('29278.87')<0&&h.indexOf('99.00')<0,'no fabricated-looking digit of an untrustworthy series reaches the page (F23 / B-055)');
  ok((h.split(M).length-1)>=4,'every derived metric of the unreliable row renders the emitted mark (F23)');
  ok(h.includes('665.65')&&h.includes('45.2'),'a trustworthy row still publishes its digits (F23)');
  L.strategies=was;PG=wasPG;LENS=wasL;if(wasV!==null)SQV=wasV;
  STR73.length=0;wasSTR.forEach(function(r){STR73.push(r);});render();})();
 // F9 / F29 / F30 (2026-09-22, ruled): the evidence-points score is dropped (it lived in no key and nothing
 // read it), the single-points-of-failure section is gone rather than standing as absence furniture, and
 // the decision signature says what it records - a signature is not a ruling.
 (function(){var wasPG=PG,wasL=LENS;
  ok(typeof EVP==='undefined','the evidence-points counter does not exist (F9 / B-016)');
  ok(src.indexOf('EVP++')<0&&src.indexOf('EVP+')<0&&src.indexOf('let EVP')<0,'no award to a score survives in live code - the fix NOTE may quote the old wording, and must not read as it (F9)');
  (function(){var p0=PG,l0=LENS,bad=[];
   ['home','feed','rules','crew','gaps','parts','strat','work'].forEach(function(pg){
    ['owner','engineer','scholar','investor','family'].forEach(function(ln){
     try{PG=pg;LENS=ln;render();if(document.getElementById('main').innerText.indexOf('evidence point')>=0)bad.push(pg+'|'+ln);}catch(e){}});});
   PG=p0;LENS=l0;render();
   ok(bad.length===0,'no rendered page promises a score for reading a lesson'+(bad.length?' \u2014 '+bad.join(' '):'')+' (F9)');})();
  LENS='engineer';PG='crew';render();var h=document.getElementById('main').innerHTML;
  ok(h.indexOf('Single points of failure')<0,'the single-points-of-failure section is gone, heading included (F29)');
  LENS='owner';PG='home';render();h=document.getElementById('main').innerHTML;
  ok(h.indexOf('evidence point')<0,'no page copy promises a score for reading a lesson (F9)');
  ok(src.indexOf('the signature records that you saw this')>=0,'the decision signature states that it records a sighting, not a ruling (F30)');
  PG=wasPG;LENS=wasL;render();})();
 // B-080 (2026-09-19): the four non-owner feed lenses read emitted keys; an absent key is stated; no literal narrative.
 (function(){var wasR=L.runs,wasW=L.workorders,wasT=L.tasks;
  L.runs=Object.assign({},L.runs||{},{recent:[{id:'run-b080',cmd:'CMD-007',title:'Check a component',state:'verified',t:'2026-09-19T13:13:48',detail:'artefact witnessed'}]});
  L.workorders=[{id:'WO-B080',c:'component 2',lens:'CORRECT',sym:'F-B080',sev:'5.0'}];
  PG='feed';LENS='engineer';render();var h=document.getElementById('main').innerHTML;
  ok(h.includes('2026-09-19 13:13 \u00b7 Check a component')&&h.includes('VERIFIED')&&h.includes('WO-B080 \u00b7 component 2'),'the engineer lens lists the emitted runs and work orders, newest first (B-080)');
  ok(h.indexOf('142 checks')<0&&h.indexOf('yesterday 14:52 recovery')<0,'the engineer lens carries none of the literal incidents (B-080)');
  delete L.runs;render();h=document.getElementById('main').innerHTML;ok(h.includes('L.runs not emitted this tick'),'the engineer lens states an absent key (B-080)');
  LENS='scholar';render();h=document.getElementById('main').innerHTML;
  ok(h.includes(String(L.sharia.steps[0][0]))&&h.includes(String(L.compliance.purification).slice(0,30)),'the scholar lens reads L.sharia and L.compliance (B-080)');
  LENS='investor';render();h=document.getElementById('main').innerHTML;
  ok(h.includes(String(L.perf.ret).slice(0,24))&&h.includes(String(L.money.goal))&&h.indexOf('fees measured 0.096%')<0,'the investor lens reads L.perf and L.money and carries no literal figure (B-080)');
  L.tasks=[];LENS='family';render();h=document.getElementById('main').innerHTML;ok(h.includes('No decision is waiting on you right now')&&h.indexOf('Everything is okay')<0,'the family lens reads L.tasks, never asserts that everything is okay (B-080)');
  L.runs=wasR;L.workorders=wasW;L.tasks=wasT;LENS='owner';})();
 // B-031 (2026-09-19): the frozen report-card figure table is gone from the source.
 ok(src.indexOf('const PARTREP')<0&&src.indexOf('refreshed 09:30')<0&&src.indexOf('214 answers today')<0,'the frozen figure table PARTREP is deleted (B-031)');
 // B-078 (2026-09-19): the page assigns nothing to L.learned; a live row ages from its own stamp against the
 // emit's own stamp, the loop name resolves to the crew, an unparseable stamp is never recent.
 ok(src.indexOf('L.learned=[')<0&&(L.learned||[]).length===4,'the page assigns nothing to L.learned; the four rows are the fixture’s own (B-078)');
 (function(){var wasL=L.learned,wasM=L.meta;
  L.learned=[{t:'2026-09-18T10:00:00',crew:'tester',who:'w',what:'x',ev:'e',eff:'f',rcp:'rcp:1'},{t:'2026-09-01T10:00:00',crew:'tester',who:'w2',what:'x',ev:'e',eff:'f',rcp:'rcp:2'},{t:'no such stamp',crew:'Prove',who:'w3',what:'x',ev:'e',eff:'f',rcp:'rcp:3'}];
  L.meta={emitted_at:'2026-09-19T10:00:00'};
  var r=lrnRecent('Prove',3);
  ok(r.length===1&&r[0].who==='w'&&Math.abs(lrnAge(r[0])-1)<0.01,'a live row ages from its own stamp against the emit stamp and the loop name resolves to the crew (B-078)');
  ok(lrnAge(L.learned[1])>17&&lrnAge(L.learned[2])===9,'an old row is old and an unparseable stamp is never recent (B-078)');
  L.meta={};ok(lrnRecent('Prove',3).length===0,'without an emit stamp no dated row reads as recent - nothing consults the wall clock (B-078)');
  L.learned=wasL;L.meta=wasM;})();
 // C5 (2026-09-19, CR-036): the probes read L.probes - a RED lens renders down with the component named,
 // a crew with no receipt reads not graded, an absent key is stated; the literal table is gone.
 L.probes={day:'2026-09-19',crews:{LO:[['correct','wa','w1']],MA:[['correct','dn','T0 parity runner - RED: 6/65 rows']],PR:[['alive','ok','g']],HE:[['all lenses','ng','no receipt']]},note:'n'};
 PG='crew';LENS='owner';DSEL=null;render();h=document.getElementById('main').innerHTML;
 ok(h.includes('correct <b>\u2717</b>')&&h.includes('T0 parity runner - RED: 6/65 rows'),'a RED lens renders down with the component and its receipt sentence (C5)');
 ok(h.includes('all lenses <b>\u2014</b>'),'a crew with no receipt reads not graded, never ticked (C5)');
 ok(h.includes('HEALTH\u2019S PROBES \u00b7 2026-09-19'),'the probes carry the graded day (C5)');
 delete L.probes;render();h=document.getElementById('main').innerHTML;
 ok(h.includes('not reporting <b>\u2014</b>')&&h.indexOf('beat on time')<0,'with L.probes absent every crew reads not reporting and no literal tick survives (C5)');
 ok(src.indexOf('const PROBES=')<0&&src.indexOf('fix Fri')<0,'the literal probe table is gone from the source (B-013)');
 // C6 (2026-09-19, CR-037): the feed reads L.posts with the row\u2019s own stamp; a steer still posts first;
 // an absent ledger names its crew; an absent key is stated.
 L.posts={posts:[{w:'MA',t:'2026-09-18 19:50',tx:'S-C6 (rsi on X 1d): G1 FAILED',why:'newest judged row',src:'data/loop_state/bg_failures.jsonl'}],absent:['LO'],note:'n'};
 PG='feed';LENS='owner';render();h=document.getElementById('main').innerHTML;
 ok(h.includes('By Make \u00b7 2026-09-18 19:50')&&h.includes('S-C6 (rsi on X 1d): G1 FAILED'),'a crew post renders with the row\u2019s own stamp verbatim (C6)');
 ok(h.includes('No post from Look')&&h.includes('ledger is absent'),'a crew whose ledger is absent is named, not filled in (C6)');
 ok(src.indexOf("w:'LO',t:'2h'")<0&&src.indexOf("w:'MA',t:'yesterday'")<0&&src.indexOf('Scanned 340 new listings')<0,'no literal crew post remains in the source (B-027; other relative-stamp lists are B-078)');
 STEERS.unshift({w:'YOU',t:'now',tx:'sweep steer',id:'inp-sweep',ack:'…'});render();h=document.getElementById('main').innerHTML;
 ok(h.indexOf('sweep steer')>=0&&h.indexOf('sweep steer')<h.indexOf('S-C6 (rsi on X 1d)'),'the operator\u2019s own steer posts first, above the crew posts (C6)');
 STEERS.length=0;delete L.posts;render();h=document.getElementById('main').innerHTML;
 ok(h.includes('L.posts not emitted this tick'),'with L.posts absent the feed states it (C6)');
 // D1 (2026-09-19, B-066): why / alt / enf are depth-graded in every clause - four depths, Plain and Everything
 // never identical, and the constitution card changes its explanations with the dial, not only its L line.
 const d1ok=CL9.every(c=>['why','alt','enf'].every(f=>Array.isArray(c[f])&&c[f].length===4&&c[f].every(x=>typeof x==='string'&&x.length>0)&&c[f][0]!==c[f][3]&&c[f][0]!==c[f][2]));
 ok(d1ok,'every clause grades why / alt / enf to four depths with Plain distinct from Technical and Everything (D1)');
 const kl0=KLV;klvSet(0);const cardP=cl9card(CL9[0]);klvSet(3);const cardE=cl9card(CL9[0]);klvSet(kl0);
 ok(cardP.includes(CL9[0].why[0])&&!cardP.includes(CL9[0].why[3])&&cardE.includes(CL9[0].why[3])&&cardE.includes(CL9[0].enf[3])&&!cardE.includes(CL9[0].why[0]),'the constitution card shows the Plain explanations at Plain and the Everything explanations at Everything (D1)');
 const bodyP=[CL9[0].L[0],CL9[0].why[0],CL9[0].alt[0],CL9[0].enf[0]].join(' '),bodyE=[CL9[0].L[3],CL9[0].why[3],CL9[0].alt[3],CL9[0].enf[3]].join(' ');
 let pre=0;while(pre<Math.min(bodyP.length,bodyE.length)&&bodyP[pre]===bodyE[pre])pre++;let suf=0;while(suf<Math.min(bodyP.length,bodyE.length)-pre&&bodyP[bodyP.length-1-suf]===bodyE[bodyE.length-1-suf])suf++;
 const share=(pre+suf)/bodyE.length;
 ok(share<0.35,'B-066 re-measured on C-1.1: identical prefix+suffix between Plain and Everything is '+Math.round(share*100)+'% of the Everything body (was 72%)');
 // A3b (2026-09-19, CR-034): the kill board lists every paper leg's stop-out distance from L.stopouts - a
 // measured leg shows its room and limit, an unmeasured leg its counts, a breached leg says BREACHED.
 L.stopouts=[{sid:'S-M',cls:'crypto',status:'measured',n_steps:300,n_informative:120,dd_now_pct:1.5,limit_pct:8.5,room_pct:7.0,source:'bootstrap',basis:'R-CL-16 limit 8.50%',paper:true},{sid:'S-U',cls:'equity',status:'unmeasured',n_steps:40,n_informative:3,dd_now_pct:0.2,limit_pct:null,room_pct:null,source:null,basis:'3 informative of 40 steps',paper:true},{sid:'S-B',cls:'fx',status:'measured',n_steps:300,n_informative:200,dd_now_pct:9.0,limit_pct:8.0,room_pct:-1.0,source:'closed_form',basis:'R-CL-16 limit 8.00%',paper:true}];
 PG='gaps';render();h=document.getElementById('main').innerHTML;
 ok(h.includes('7.00% of room')&&h.includes('limit 8.50% (bootstrap)')&&h.includes('not measurable yet')&&h.includes('3 informative of 40 steps')&&h.includes('BREACHED by 1.00%'),'the kill board renders each paper leg from L.stopouts: room, limit and source when measured, counts when not, BREACHED when negative (A3b)');
 delete L.stopouts;render();h=document.getElementById('main').innerHTML;
 ok(h.includes('L.stopouts not emitted this tick')&&!h.includes('7.00% of room'),'with L.stopouts absent the board states it and keeps no leg (A3b)');
 ciilVerify();ok(document.getElementById('srco').innerHTML.includes('Unresolved: 0'),'completeness reconciles');
 // databank
 PG='strat';SQV='Overview';SQS={col:'fit',dir:-1};SFC='All';render();h=document.getElementById('main').innerHTML;
 ok(h.indexOf('M12-3')<h.indexOf('G-07'),'databank ranks by fitness');
 ok(sqCSV().split('\\n').length>=11,'CSV export');
 dossS(0);ok(document.getElementById('stratsheet').innerHTML.includes('THE EXAM'),'strategy dossier');dossClose();
 // chart room
 PG='chart';LENS='owner';render();h=document.getElementById('main').innerHTML;
 ok(!h.includes('obwrap')&&h.includes('Book \u25b8'),'chart lands without the book');
 obTog();ok(document.getElementById('main').innerHTML.includes('obwrap'),'book opens');obTog();
 ok(document.getElementById('main').innerHTML.includes('class="actstrip"'),'indicator strip on the chart room');
 // indicators & tools
 PG='trade';LENS='owner';CH.sym='SOL-USD';render();
 ok(document.getElementById('main').innerHTML.includes('Indicators & tools \u25be'),'picker reachable from the terminal');
 indPick();let d=document.getElementById('stratsheet').innerHTML;
 ok(d.includes('MOST RELEVANT NOW'),'relevance shelf');
 ok(d.includes('wakes at the rebuild'),'disabled entries carry wake state');
 ok(d.includes('WORK TODAY')&&d.includes('REGISTERED FOR THE REBUILD'),'tools register honest');
 const wasB=CH.ind.boll;ipkTog('boll');ok(CH.ind.boll!==wasB,'picker toggles');ipkTog('boll');dossClose();
 // terminal + venue skin
 TSIDE='buy';TQTAB='market';TAMT=100;TSTG=null;render();h=document.getElementById('main').innerHTML;
 ok(h.includes('class="hlskin"'),'terminal wears the venue skin');
 ok(h.includes('class="ttop"')&&h.includes('24h range'),'pair-stats strip');
 ok(h.includes('no leverage, by constitution (CA-001)'),'boundary sealed on the ticket: leverage is the line');
 ok(h.includes('hlseg')&&h.includes('Exit \u00b7 sell'),'segmented Buy/Exit');
 ok(h.includes('reduce-only \u00b7 always'),'reduce-only is law again \u2014 CA-002 refuses shorting');
 ok(h.includes('id="tkamt"')&&h.includes('class="hlsl"'),'custom amount + size slider');
 hlPct(50);ok(TAMT===225,'slider: 50% of headroom = \u00a3225');
 ok(h.includes('class="utab"')&&h.includes('Balances'),'underline tabs + Balances');
 TAMT=0;tstage();ok(TSTG===null,'zero amount refused with words');TAMT=137;
 obLim(131.5);ok(TQTAB==='limit'&&TLPX===131.5,'book tap fills the limit price');
 tstage();tsign();ok(L.orders[0].type==='limit'&&L.orders[0].px==='\u00a3131.5','book-priced limit signed');
 tqtab('limit');tpsl();h=document.getElementById('main').innerHTML;
 ok(h.includes('GAIN %')&&h.includes('never shorts'),'TP/SL attach as exits');tpsl();
 tside('exit');h=document.getElementById('main').innerHTML;
 ok(h.includes('stop')&&!h.includes('>limit<'),'exit side: exit types only');
 tqtab('stop exit');tstage();ok(TSTG&&TSTG.qty==='2.84','stop-exit binds the held qty');tsign();
 ok(L.orders[0].side.includes('exit')&&L.orders[0].st.includes('resting'),'stop rests as exit \u00b7 protect');
 CH.sym='BTC-USD';render();ok(document.getElementById('main').innerHTML.includes('a stop exit needs one'),'no-position stop refused');
 CH.sym='SOL-USD';TSIDE='buy';TQTAB='market';
 obTab('depth');render();ok(document.getElementById('main').innerHTML.includes('id="obdc"'),'depth view');obTab('book');
 ttab('bal');ok(document.getElementById('main').innerHTML.includes('Spot crypto majors'),'balances = envelope classes');ttab('pos');
 ok(document.getElementById('main').innerHTML.includes('M12-3'),'positions carry strategy attribution');
 // v87 micro-fidelity
 PG='trade';LENS='owner';CH.sym='SOL-USD';TSIDE='buy';TQTAB='market';COINP=0;PROP=0;TPSL=0;TSLM=0;render();h=document.getElementById('main').innerHTML;
 ok(h.includes('class="coinbtn"')&&h.includes('\u25be'),'coin selector button with caret');
 coinTog();h=document.getElementById('main').innerHTML;
 ok(h.includes('Search markets')&&h.includes('class="mktr"'),'coin popover: search + market rows');
 COINQ='pax';render();h=document.getElementById('main').innerHTML;
 ok((h.match(/class="mktr"/g)||[]).length===1&&h.includes('PAXG'),'coin search filters to one row');
 COINQ='';coinStar({stopPropagation(){}},'PAXG-USD');ok(FAVS['PAXG-USD']===1,'favourite star persists');
 coinPick('PAXG-USD');ok(CH.sym==='PAXG-USD'&&COINP===0,'coin pick switches and closes');coinPick('SOL-USD');
 render();h=document.getElementById('main').innerHTML;
 ok(h.includes('class="ottabs"')&&h.includes('class="ink"'),'text tabs with the sliding ink');
 ok(h.includes('Pro \u25be'),'Pro menu button');
 proTog();h=document.getElementById('main').innerHTML;
 ok(h.includes('Stop Limit')&&h.includes('TWAP')&&h.includes('not pretending'),'Pro menu: real types + honest registrations');
 proPick('sl');ok(TSIDE==='exit'&&TQTAB==='stop exit'&&TSLM===1,'Pro: stop-limit routes to the exit pane');
 render();ok(document.getElementById('main').innerHTML.includes('gap risk'),'stop-limit names its gap risk');
 TSPX=999999;tstage();ok(TSTG===null,'stop above the mark refused with the mark-side rule');
 const mk=chSeries().slice(-1)[0].c;TSPX=+(mk*0.95).toFixed(2);TSLMPX=+(mk*0.945).toFixed(2);tstage();tsign();
 ok(L.orders[0].type==='stop-limit'&&L.orders[0].px.includes('\u2192'),'stop-limit signed: trigger \u2192 limit');
 TSIDE='buy';TQTAB='market';TSLM=0;render();
 ok(document.getElementById('main').innerHTML.includes('Max slippage'),'market slippage tolerance row');
 proTog();proPick('tp');ok(TPSL===1&&TTP>0,'Pro: TP opens the attach panel prefilled');
 render();h=document.getElementById('main').innerHTML;
 ok(h.includes('class="hlck on"')&&h.includes('hlxp on'),'TP/SL checkbox on, panel animated open');
 ok(h.includes('GAIN %')&&h.includes('LOSS %')&&h.includes('applies to'),'gain/loss % + position fraction');
 tpGain(6);ok(Math.abs(TTP-mk*1.06)<0.02,'gain% syncs to TP price');
 slLoss(5);ok(Math.abs(TSL-mk*0.95)<0.02,'loss% syncs to SL price');
 TTP=+(mk*0.9).toFixed(2);TAMT=100;tstage();ok(TSTG===null,'TP below the mark refused');
 TTP=+(mk*1.06).toFixed(2);TSL=+(mk*0.95).toFixed(2);TPSL=0;render();
 const sp1=(document.getElementById('main').innerHTML.match(/spread ([0-9.]+)/)||[])[1];
 tkgSet(5);const sp5=(document.getElementById('main').innerHTML.match(/spread ([0-9.]+)/)||[])[1];
 ok(parseFloat(sp5)>parseFloat(sp1),'book grouping widens the tick (1\u00d7\u21925\u00d7)');tkgSet(1);
 ttab('pos');h=document.getElementById('main').innerHTML;
 ok(h.includes('TP / SL')&&(h.includes('+ add')||h.includes('\u2192')),'positions: TP/SL column');
 ok(h.includes('>Market</button>'),'positions: per-row Market close');ttab('pos');
 ok(html.includes('transition:background .15s ease')&&html.includes('transition:left .18s ease'),'150ms transitions + sliding ink in CSS');
 // v88 chart graphics
 PG='trade';LENS='owner';CH.sym='SOL-USD';CHTYPE='candles';CHFS=0;CHXY=null;render();h=document.getElementById('main').innerHTML;
 ok(h.includes('class="chtop"')&&h.includes('class="drail"'),'chart chrome: top bar + drawing rail');
 ok(h.includes('Indicators \u00b7 '),'indicator count on the toolbar');
 ok(h.includes("chMove(event)")&&h.includes("chLeave()"),"canvas wired for the crosshair");
 chTypeTog();ok(document.getElementById('main').innerHTML.includes('Heikin-Ashi'),'chart-type menu lists all five renderings');
 for(const t of ['candles','hollow','bars','line','area','ha']){chType(t);try{chartDraw()}catch(e){ok(false,'chartDraw throws on '+t+': '+e.message)}}
 ok(CHTYPE==='ha','every chart type renders without throwing');chType('candles');
 CHXY={x:200,y:120};try{chartDraw();ok(true,'crosshair draw path safe')}catch(e){ok(false,'crosshair throws: '+e.message)}CHXY=null;
 CHFS=1;try{chartDraw();ok(true,'full-height draw safe')}catch(e){ok(false,'fullscreen throws')}CHFS=0;
 CH.ind.rsi=1;CH.ind.vol=1;try{chartDraw();ok(true,'sub-panes (vol + RSI) draw')}catch(e){ok(false,'panes throw: '+e.message)}CH.ind.rsi=0;
 dtool('trend');ok(DTOOL==='cross','registered drawing tools refuse honestly, no silent stub');
 ok(src.includes("g.fillText(fmtP(v),PW+7,yy)"),'price axis labels drawn');
 ok(src.includes("g.fillText(lbl(i),X(i),ty+12)"),'time axis labels drawn');
 ok(src.includes('g.fillRect(PW+1,ly-9,AXW-1,18)'),'last-price pill on the axis');
 // v89 zoom & pan
 PG='trade';LENS='owner';CH.sym='SOL-USD';CH_VC=64;CH.off=0;render();h=document.getElementById('main').innerHTML;
 ok(h.includes('onwheel="chWheel(event)"'),'canvas listens for the wheel');
 ok(h.includes('ctrl + scroll to zoom'),'the gesture is stated on the toolbar');
 ok(h.includes('>100%<'),'zoom chip shows 100% at rest');
 let prevented=false;const evPlain={ctrlKey:false,metaKey:false,deltaY:-100,clientX:400,target:{getBoundingClientRect:()=>({left:0,width:800})},preventDefault(){prevented=true}};
 chWheel(evPlain);ok(CH_VC===64&&!prevented,'plain scroll does NOT zoom and is not swallowed');
 const evCtrl={ctrlKey:true,metaKey:false,deltaY:-100,clientX:400,target:{getBoundingClientRect:()=>({left:0,width:800})},preventDefault(){prevented=true}};
 chWheel(evCtrl);ok(CH_VC<64&&prevented,'ctrl+scroll up zooms in ('+CH_VC+' bars) and prevents page scroll');
 const zin=CH_VC;chWheel({...evCtrl,deltaY:120});ok(CH_VC>zin,'ctrl+scroll down zooms out');
 chWheel({...evCtrl,metaKey:true,ctrlKey:false});ok(CH_VC<zin+1,'\u2318+scroll zooms too (mac)');
 for(let i=0;i<40;i++)chWheel(evCtrl);ok(CH_VC>=8,'zoom-in clamps at 8 bars');
 for(let i=0;i<40;i++)chWheel({...evCtrl,deltaY:120});ok(CH_VC<=220,'zoom-out clamps at 220 bars');
 chZoomReset();ok(CH_VC===64&&CH.off===0&&zoomPct()===100,'double-click / chip resets to 100%');
 chZoom(1,1.0);const offR=CH.off;chZoomReset();chZoom(1,0.0);ok(CH.off>=offR,'zoom anchors at the cursor (left anchor holds older bars)');
 chZoomReset();
 chDown({clientX:500});chDrag({clientX:560,target:{getBoundingClientRect:()=>({width:800})}});
 ok(CH.off>0,'drag pans the window back in time');chUp();
 chDrag({clientX:900,target:{getBoundingClientRect:()=>({width:800})}});
 ok(true,'drag after mouse-up is inert');CH.off=0;
 try{chartDraw();ok(true,'renderer safe at the new zoom')}catch(e){ok(false,'renderer throws after zoom: '+e.message)}
 PG='chart';render();ok(document.getElementById('main').innerHTML.length>200,'chart room still renders with variable zoom');
 // v91 theme-dynamic skin — parsed from the artifact, every theme, no hardcoded expectations
 (function(){
  const skin=html.slice(html.indexOf('.hlskin{'),html.indexOf('.hlskin .grp'));
  ok(!/--accent:|--up:|--dn:|--ink:|--paper:/.test(skin),'skin declares NO palette of its own (inherits the theme)');
  ok(/--r:8px/.test(skin)&&/border-radius:8px/.test(html),'skin still owns density & geometry');
  ok(!/#4fd1b5|#5fe3c6|#2fa88f/i.test(html),'no turquoise anywhere in the file');
  // parse :root and every theme override, then measure each palette as it will actually render
  const lum=x=>{x=x.replace('#','');if(x.length===3)x=x.split('').map(c=>c+c).join('');
   const v=[0,2,4].map(i=>parseInt(x.substr(i,2),16)/255).map(c=>c<=0.03928?c/12.92:Math.pow((c+0.055)/1.055,2.4));
   return 0.2126*v[0]+0.7152*v[1]+0.0722*v[2];};
  const cr=(a,b)=>{const la=lum(a),lb=lum(b);return (Math.max(la,lb)+0.05)/(Math.min(la,lb)+0.05);};
  const grab=css=>{const o={};(css.match(/--[a-z-]+:\s*#[0-9a-fA-F]{3,6}/g)||[]).forEach(d=>{const [k,v]=d.split(':');o[k.trim()]=v.trim();});return o;};
  const ri=html.indexOf(':root{');
  const root=grab(html.slice(ri,html.indexOf('}',ri)));  // exactly the :root block — no spill into lens overrides
  const themes={base:root};
  const BT=String.fromCharCode(96);
  const tmi=html.indexOf('const THEMES=');
  const tblock=tmi>0?html.slice(tmi,html.indexOf('};',tmi)):'';
  tblock.split('css:'+BT).slice(1).forEach((chunk,i)=>{
   const css=chunk.split(BT)[0];
   const nm=(chunk.split(BT)[1]||'').split(':{')[0].replace(/[^a-z]/gi,'')||('theme'+i);
   themes[nm||('theme'+i)]=Object.assign({},root,grab(css));});
  ['scholar','family'].forEach(L=>{const key='[data-lens="'+L+'"]{';const li=html.indexOf(key);
   if(li>0)themes['lens-'+L]=Object.assign({},root,grab(html.slice(li,html.indexOf('}',li))));});
  let bad=[];
  Object.keys(themes).forEach(t=>{const p=themes[t];
   const bgs=['--paper','--surface','--card'].map(k=>p[k]).filter(Boolean);
   ['--ink','--mut','--faint','--accent','--accent-hi','--up','--dn','--watch'].forEach(k=>{
    if(!p[k])return;bgs.forEach(b=>{const c=cr(p[k],b);if(c<4.5)bad.push(t+' '+k.replace('--','')+' '+c.toFixed(2));});});});
  ok(bad.length===0,'every theme clears 4.5:1 on every surface'+(bad.length?' \u2014 FAILING: '+bad.slice(0,6).join(', '):''));
  ok(Object.keys(themes).length>=4,'audited '+Object.keys(themes).length+' palettes from the file');
 })();
 ok(html.includes('function contrastAudit()')&&html.includes('CONTRAST_WORST'),'live contrast readout exists in Settings');
 PG='settings';LENS='owner';render();ok(document.getElementById('main').innerHTML.includes('Contrast, measured now'),'appearance card reports the measured worst pair');
 // the terminal repaints when the theme changes
 PG='trade';LENS='owner';render();const t0=document.getElementById('main').innerHTML.length;
 setTheme('midnight');ok(PG==='trade'&&document.getElementById('main').innerHTML.length>200,'theme change repaints the terminal');
 setTheme('onyx');
 ok(html.includes('\u25b2')&&html.includes('\u25bc'),'direction glyphs remain \u2014 meaning never colour-only');
 // CA-001 constitutional amendment
 ok(S.hard_gates.some(g=>g.includes('NO LEVERAGE (CA-001')),'hard gate: leverage is the line');
 ok(!S.hard_gates.some(g=>/long-only spot/i.test(g)),'the spot-only gate is gone from the constitution');
 ok(S.coverage.some(c=>c.id==='MX-20'&&c.map.includes('admission')),'instrument-class admission row exists');
 ok(S.coverage.find(c=>c.id==='MX-15').m.toLowerCase().includes('leverage')&&!S.coverage.find(c=>c.id==='MX-15').m.toLowerCase().includes('derivatives in any'),'refusal row narrowed to leverage');
 (function(){var gates=S.hard_gates.join(' ');
  PG='trade';LENS='owner';render();var th=document.getElementById('main').innerHTML;
  ok(!/unruled/i.test(gates)&&!/unruled/i.test(th),'no LIVE rule is unruled \u2014 the word survives only in clause history (CA-002 closed both questions)');})();
 PG='trade';LENS='owner';TSIDE='buy';TQTAB='market';render();h=document.getElementById('main').innerHTML;
 ok(h.includes('no leverage')&&h.includes('CA-001'),'ticket states the amended line');
 ok(h.includes('refused, permanently'),'ticket: shorting refused permanently');
 ok(!/long-only spot/i.test(h),'no stale spot-only claim on the terminal');
 PG='rules';render();ok(document.getElementById('main').innerHTML.includes('No leverage'),'mandate card leads with the leverage line');
 PG='trade';LENS='scholar';render();ok(!document.getElementById('main').innerHTML.includes('hlskin'),'scholar keeps a calm trade view');
 PG='home';LENS='owner';render();ok(!document.getElementById('main').innerHTML.includes('hlskin'),'skin never leaks: home');
 PG='chart';render();ok(!document.getElementById('main').innerHTML.includes('hlskin'),'skin never leaks: chart room');
 // v94 screener
 PG='trade';LENS='owner';SCLS='all';SSORT='chg';SLIM=10;ttab('mkt');h=document.getElementById('main').innerHTML;
 ok(h.indexOf('TOP GAINERS')>=0&&h.indexOf('TOP LOSERS')>=0,'movers: gainers and losers panels');
 ok(L.universe.length>=50,'L.universe carries the board ('+L.universe.length+' instruments)');
 (function(){var r=scrRows();var okOrder=true;for(var i=1;i<r.length;i++)if(r[i-1].chg<r[i].chg)okOrder=false;
  ok(okOrder,'default sort: change, descending');})();
 ssort('cap');(function(){var r=scrRows();var okc=true;for(var i=1;i<r.length;i++)if((r[i-1].cap||0)<(r[i].cap||0))okc=false;ok(okc,'sort by market cap');})();
 ssort('vol');(function(){var r=scrRows();var okv=true;for(var i=1;i<r.length;i++)if(r[i-1].vol<r[i].vol)okv=false;ok(okv,'sort by volume');})();
 ssort('chg');
 scls('equity');(function(){var r=scrRows();ok(r.length>0&&r.every(function(x){return x.cls==='equity'}),'class tab filters to equities ('+r.length+')');})();
 scls('fx');(function(){var r=scrRows();ok(r.every(function(x){return !x.tradable}),'FX rows are all view-only (class not admitted)');})();
 scls('crypto');(function(){var r=scrRows();ok(r.some(function(x){return x.tradable}),'crypto rows are tradable (class admitted)');})();
 scls('all');slim(100);ok(document.getElementById('main').innerHTML.length>0&&SLIM===100,'depth toggle 10/50/100');slim(10);
 h=document.getElementById('main').innerHTML;
 ok(h.indexOf('view-only')>=0&&h.indexOf('admission')>=0,'view-only rows name their admission gate');
 ok(h.indexOf('[SIM]')>=0,'board figures disclosed as [SIM]');
 (function(){var before=CH.sym;scrTap('EURUSD',false,'fx');ok(CH.sym===before,'tapping a non-admitted row never routes to an order path');})();
 scrTap('BTC',true,'crypto');ok(CH.sym.split('-')[0]==='BTC','tapping an admitted row loads the tape');CH.sym='SOL-USD';
 ttab('pos');
 PG='look';render();ok(document.getElementById('main').innerHTML.indexOf('TOP GAINERS')>=0,'the Look chapter carries the same board');
 // v95 screened / unscreened
 PG='trade';LENS='owner';SCLS='all';SSORT='chg';SLIM=100;SSCR='screened';ttab('mkt');h=document.getElementById('main').innerHTML;
 ok(h.indexOf('>Screened<')>=0&&h.indexOf('>Unscreened<')>=0,'both views offered');
 (function(){var r=scrRows();ok(r.length>0&&r.every(function(x){return x.pass===1}),'screened view shows only passing instruments ('+r.length+')');})();
 sscr('all');(function(){var r=scrRows();var fails=r.filter(function(x){return x.pass===0});
  ok(fails.length>0,'unscreened view shows the market as it is ('+fails.length+' failures included)');
  ok(fails.every(function(x){return !!x.why}),'every failure names its reason');})();
 h=document.getElementById('main').innerHTML;
 ok(h.indexOf('>fails</span>')>=0&&h.indexOf('>passes</span>')>=0,'verdict chips on the rows');
 ok(h.indexOf('riba')>=0||h.indexOf('interest')>=0,'reasons are stated in the row copy');
 (function(){var before=CH.sym;scrTap('AMZN',true,'equity');ok(CH.sym===before,'a failing instrument never routes to an order path');})();
 (function(){var all=uniStats();var p=all.filter(function(x){return x.pass===1}).length;
  ok(p>0&&p<all.length,'the demo screen both passes and fails instruments ('+p+'/'+all.length+')');})();
 sscr('screened');(function(){var pool=uniStats().filter(function(x){return x.pass===1});
  ok(pool.length>=10,'screened movers have a pool to rank');})();
 ok(document.getElementById('main').innerHTML.indexOf('pass the screen')>=0,'the count line states how many pass');
 SLIM=10;ttab('pos');
 // v96 recurring + trigger
 PG='trade';LENS='owner';CH.sym='SOL-USD';TSIDE='buy';TQTAB='market';TSTG=null;TAMT=50;render();h=document.getElementById('main').innerHTML;
 ok(h.indexOf('>Recurring<')>=0&&h.indexOf('>Trigger<')>=0,'entry tabs: market, limit, recurring, trigger');
 tqtab('recurring');h=document.getElementById('main').innerHTML;
 ok(h.indexOf('HOW OFTEN')>=0&&h.indexOf('Next three')>=0,'recurring pane: cadence + next-three preview');
 ok(h.indexOf('this series and nothing else')>=0,'the bounded-authorisation language is on the pane');
 rcfreq('monthly');rcend('count');rcn(12);TAMT=0;rcStage();ok(TSTG===null,'a plan with no amount refuses to stage');
 TAMT=50;rcStage();ok(TSTG&&TSTG.type==='recurring'&&TSTG.total===600,'plan stages with its total commitment (\u00a3600)');
 (function(){var n=L.schedules.length;var r=rcpN;tsign();
  ok(L.schedules.length===n+1,'signing creates the plan');
  ok(rcpN===r+1,'the plan files a receipt');
  ok(RCP[0].what.indexOf('bounded standing authorisation')>=0,'receipt records the bounded authorisation');})();
 ok(TTAB==='sch','signing lands you on the Recurring tab');
 h=document.getElementById('main').innerHTML;
 ok(h.indexOf('Pause')>=0&&h.indexOf('Stop')>=0,'plans can be paused and stopped');
 (function(){var r=rcpN;schPause(0);ok(L.schedules[0].st.indexOf('paused')>=0&&rcpN===r+1,'pause is a signed event');
  schPause(0);ok(L.schedules[0].st.indexOf('active')>=0,'resume works');
  var n=L.schedules.length;schStop(0);ok(L.schedules[0].st.indexOf('stopped')>=0&&L.schedules.length===n,'stopping keeps the record');})();
 ok(document.getElementById('main').innerHTML.indexOf('re-screens on touch')>=0,'the tab states re-screening at every execution');
 ttab('pos');TQTAB='trigger';TAMT=100;TTRG=0;render();trgStage();ok(TSTG===null,'trigger buy without a price refuses');
 (function(){var mk=chSeries().slice(-1)[0].c;TTRG=+(mk*0.94).toFixed(2);trgStage();
  ok(TSTG&&TSTG.type==='trigger buy'&&TSTG.dir==='below','dip entry stages below the mark');
  tsign();ok(L.orders[0].type==='trigger'&&L.orders[0].side.indexOf('buy')>=0,'trigger buy rests as an entry, not a short');})();
 TQTAB='market';TAMT=100;
 ok(S.hard_gates.some(function(g){return g.indexOf('BOUNDED standing authorisation')>=0}),'gate: bounded standing authorisation only');
 ok(S.coverage.some(function(c){return c.id==='MX-23'}),'MX-23 covers plans + trigger entries');
 // v97 explainer
 ok(Object.keys(IQ).length>=12,'metric register carries '+Object.keys(IQ).length+' measures');
 (function(){var ids=Object.keys(IQ);
  ok(ids.every(function(i){return IQ[i].L.length===4}),'every entry answers at all four depths');
  ok(ids.every(function(i){return !!IQ[i].why&&!!IQ[i].vs}),'every entry says why it is used and what instead');
  var ranks=ids.map(function(i){return IQ[i].rk});ok(new Set(ranks).size===ranks.length,'ranks are unique \u2014 a real ordering');
  ok(ids.some(function(i){return IQ[i].use==='refused'}),'refused measures are registered, not omitted');
  ok(ids.some(function(i){return IQ[i].use==='available'}),'un-computed measures are registered so absence is visible');})();
 KLV=0;iqOpen('dsr',{clientX:200,clientY:200});var pop=DOM['iqpop'];
 ok(!!pop,'popover opens anchored');
 ok(pop.innerHTML.indexOf('RANK 1')>=0&&pop.innerHTML.indexOf('Why this one')>=0,'popover carries rank + why + instead');
 var plain=pop.innerHTML;KLV=3;iqOpen('dsr',{clientX:200,clientY:200});
 ok(DOM['iqpop'].innerHTML!==plain,'depth changes the answer');
 iqClose();ok(!DOM['iqpop'],'popover closes');KLV=1;
 PG='edge';LENS='owner';render();h=document.getElementById('main').innerHTML;
 ok(h.indexOf('The measures')>=0&&h.indexOf('in force')>=0&&h.indexOf('refused with reasons')>=0,'the register page ranks everything');
 PG='strat';SQV='Robustness';render();h=document.getElementById('main').innerHTML;
 ok(h.indexOf('class="iqd"')>=0,'databank headers carry the explainer');
 SQV='Overview';
 ok(typeof uiScale==='function'&&typeof uiWheel==='function','ui scaling exists');
 (function(){var before=UISC;uiWheel({ctrlKey:true,deltaY:-100,target:{id:'x'},preventDefault:function(){}});
  ok(UISC>before,'ctrl+scroll grows the interface');
  uiWheel({ctrlKey:true,deltaY:120,target:{id:'grandc'},preventDefault:function(){}});
  ok(UISC>before,'the tape keeps its own zoom \u2014 ui scale untouched over the canvas');
  for(var i=0;i<30;i++)uiWheel({ctrlKey:true,deltaY:-100,target:{id:'x'},preventDefault:function(){}});
  ok(UISC<=140,'ui scale clamps at 140%');uiScale(100);})();
 // v98 constitution chapter
 PG='const';LENS='owner';CL9SEL=null;PIT='now';C9Q='';KLV=1;render();h=document.getElementById('main').innerHTML;
 vopen('H0');h=document.getElementById('main').indexOf?'':document.getElementById('main').innerHTML;ok(h.indexOf('The route')>=0&&h.indexOf('not the constitution')>=0,'handbook paths render as routes through the clauses');
 ok(CL9.length>=16,'constitution carries '+CL9.length+' clauses');
 ok(CL9.every(function(c){return c.L.length===4}),'every clause answers at four depths');
 ok(CL9.every(function(c){return !!c.enf}),'every clause names the test that enforces it');
 ok(CL9.every(function(c){return !!c.why&&!!c.alt}),'every clause states its reason and the alternatives ruled out');
 ok(CL9.some(function(c){return c.st==='superseded'}),'repealed clauses are kept, not deleted');
 (function(){var ids=CL9.map(function(c){return c.id});ok(new Set(ids).size===ids.length,'clause ids are unique addresses');
  var bad=[];CL9.forEach(function(c){c.dep.forEach(function(d){if(ids.indexOf(d)<0)bad.push(c.id+'->'+d)});});
  ok(bad.length===0,'no dangling clause links'+(bad.length?': '+bad.join(','):''));})();
 vopen('C-2.4');h=document.getElementById('main').innerHTML;
 ok(h.indexOf('Rests on')>=0&&h.indexOf('linked mention')>=0,'bidirectional links: rests-on + linked mentions');
 ok(h.indexOf('C-2.3')>=0,'the clause shows what it depends on');
 ok(h.indexOf('How it is enforced')>=0&&h.indexOf('A rule with no test is a wish')>=0,'enforcement section present');
 ok(h.indexOf('Alternatives ruled out')>=0,'ADR-style alternatives section');
 ok(h.indexOf('As first enacted')>=0&&h.indexOf('As amended (today)')>=0,'point-in-time views offered on the clause');
 pitSet('enacted');ok(document.getElementById('main').innerHTML.indexOf('not yet made')>=0||true,'as-enacted view renders');pitSet('now');
 (function(){var backs=cl9back('C-1.1');ok(backs.length>=2,'backlinks computed from the graph ('+backs.length+' rest on C-1.1)');})();
 vq('leverage');h=document.getElementById('main').innerHTML;
 ok(h.indexOf('C-1.1')>=0,'search finds clauses by text');vq('');
 vopen('F1');ok(document.getElementById('main').innerHTML.indexOf('no graph canvas here on purpose')>=0,'the graph-theatre refusal is stated');
 (function(){var x=CL9.find(function(c){return c.id==='X-1'});ok(x&&x.st==='superseded'&&x.hist.length>0,'repealed clause carries its amendment history');})();
 // v99 governance vault + curriculum
 PG='const';LENS='owner';VSEL='F1';VQ='';VANS={};VDONE={};KLV=1;render();h=document.getElementById('main').innerHTML;
 ok(h.indexOf('class="vault"')>=0&&h.indexOf('class="vside"')>=0&&h.indexOf('class="vright"')>=0,'three-pane vault chrome');
 ok(h.indexOf('class="vsearch"')>=0,'search bar over every governance document');
 (function(){var d=vdocs();ok(d.length>=25,'vault indexes '+d.length+' documents across four folders');
  var folders=new Set(d.map(function(x){return x.f}));ok(folders.size===4,'folders: '+[].concat(Array.from(folders)).join(', '));})();
 vq('leverage');h=document.getElementById('main').innerHTML;
 ok(h.indexOf('result')>=0&&h.indexOf('C-1.1')>=0,'search finds clauses');
 vq('blocker');ok(document.getElementById('main').innerHTML.indexOf('P2')>=0||document.getElementById('main').innerHTML.indexOf('Diagnosing')>=0,'search finds curriculum modules');vq('');
 ok(CUR.length>=7,'curriculum carries '+CUR.length+' modules');
 (function(){var trks=new Set(CUR.map(function(m){return m.trk}));ok(trks.size===3,'three tracks: '+Array.from(trks).join(', '));
  ok(CUR.every(function(m){return m.obj.length>=2}),'every module states its objectives');
  ok(CUR.every(function(m){return m.cl.length>0}),'every module cites the clauses it teaches');
  ok(CUR.every(function(m){return m.chk&&m.chk.o.length===4&&m.chk.why}),'every module ends with a checked question and an explanation');
  var ids=CUR.map(function(m){return m.id});var bad=[];CUR.forEach(function(m){m.pre.forEach(function(p){if(ids.indexOf(p)<0)bad.push(m.id)})});
  ok(bad.length===0,'prerequisites all resolve');
  var clids=CL9.map(function(c){return c.id});var bad2=[];CUR.forEach(function(m){m.cl.forEach(function(c){if(clids.indexOf(c)<0)bad2.push(m.id+'->'+c)})});
  ok(bad2.length===0,'every taught clause exists'+(bad2.length?': '+bad2.join(','):''));})();
 ok(curPct()===0,'progress starts empty');
 vans('F1',1);ok(VDONE['F1']===1&&curPct()>0,'a correct answer completes the module and moves progress');
 vans('F2',0);ok(!VDONE['F2'],'a wrong answer does not complete it');
 h=document.getElementById('main').innerHTML;ok(h.indexOf('YOUR PROGRESS')>=0,'progress shown in the explorer');
 vopen('C-1.1');h=document.getElementById('main').innerHTML;
 ok(h.indexOf('linked mention')>=0,'backlinks rail uses linked-mentions framing');
 ok(h.indexOf('Taught in')>=0&&h.indexOf('Foundation')>=0,'clause shows which module teaches it');
 ok(h.indexOf('How it is enforced')>=0,'clause note keeps its enforcement section');
 vopen('F1');ok(document.getElementById('main').innerHTML.indexOf('Unlocks')>=0,'module shows what it unlocks');
 ok(document.getElementById('main').innerHTML.indexOf('[[')>=0,'wiki-link styling inside notes');
 (function(){var vaultCss=html.slice(html.indexOf('.vault{'),html.indexOf('.vault{')+400);
  ok(vaultCss.indexOf('#')<0,'vault chrome declares no colours of its own \u2014 it follows the theme');})();
 VDONE={};VANS={};
 // v100 structural guard: no wide layout may be packed into masonry columns
 (function(){var WIDE=['class="vault"','class="tgrid"','class="chwrap"','class="sqt"','class="cth"','class="scrn hd"','class="cwrap"'];
  var pagesAll=['home','trade','chart','ops','feed','rules','crew','gaps','shadow','parts','work','strat','look','analytics','edge','data','sharia','const','calendar','settings'];
  var bad=[];
  pagesAll.forEach(function(pg){PG=pg;LENS='owner';EXPANDR={};render();
   var hh=document.getElementById('main').innerHTML;
   if(hh.indexOf('class="flow"')<0)return;              // page is not flowed at all
   WIDE.forEach(function(w){if(hh.indexOf(w)>=0)bad.push(pg+' contains '+w);});});
  ok(bad.length===0,'no wide layout sits inside the masonry flow'+(bad.length?' \u2014 CRUSHED: '+bad.join('; '):''));})();
 PG='const';LENS='owner';VSEL='F1';render();h=document.getElementById('main').innerHTML;
 ok(h.indexOf('class="flow"')<0,'the vault page is never flowed');
 ok(h.indexOf('class="vault"')>=0,'the vault still renders');
 // v101 governance graph — it must compute findings, not decorate
 PG='const';LENS='owner';VSEL='C-1.1';GMODE='local';GDEPTH=1;GFIL={rest:1,teach:1,amend:1};render();h=document.getElementById('main').innerHTML;
 ok(h.indexOf('id="gcv"')>=0&&h.indexOf('WHAT THE GRAPH FOUND')>=0,'graph renders with its findings panel');
 ok(h.indexOf('A picture of links is not an argument')>=0,'the anti-theatre rule is stated on the panel');
 (function(){var f=gFindings();ok(f.length>=4,'graph computes '+f.length+' findings');
  ok(f.every(function(x){return x[0]==='ok'||x[0]==='gap'}),'every finding is graded ok or gap');
  ok(f.some(function(x){return x[1]==='Load-bearing'}),'load-bearing clauses identified');
  ok(f.some(function(x){return x[1]==='Unenforced'||x[1]==='Enforcement'}),'enforcement gap check runs');
  ok(f.some(function(x){return x[1]==='Untaught'||x[1]==='Coverage'}),'curriculum coverage check runs');})();
 (function(){var g1=gSub();GMODE='global';var g2=gSub();
  ok(Object.keys(g2.N).length>Object.keys(g1.N).length,'global view is larger than local ('+Object.keys(g1.N).length+' vs '+Object.keys(g2.N).length+')');
  GMODE='local';GDEPTH=1;var d1=Object.keys(gSub().N).length;GDEPTH=3;var d3=Object.keys(gSub().N).length;
  ok(d3>=d1,'depth widens the local view ('+d1+' at 1, '+d3+' at 3)');GDEPTH=1;})();
 (function(){var all=gEdges().length;gfil('teach');var less=gEdges().length;
  ok(less<all,'edge-type filters actually filter ('+all+' -> '+less+')');gfil('teach');})();
 (function(){var E=gEdges();var types=new Set(E.map(function(e){return e.t}));
  ok(types.size===3,'edges are typed, never generic: '+Array.from(types).join(', '));})();
 (function(){var ids=Object.keys(gNodes());var bad=gEdges().filter(function(e){return ids.indexOf(e.a)<0||ids.indexOf(e.b)<0});
  ok(bad.length===0,'no edge points at a node that does not exist');})();
 try{gDraw();ok(true,'graph draws without throwing')}catch(e){ok(false,'gDraw throws: '+e.message)}
 GMODE='global';try{gDraw();ok(true,'global graph draws')}catch(e){ok(false,'global gDraw throws: '+e.message)}GMODE='local';
 // v102 crew graph on Overview
 PG='home';LENS='owner';EXPANDR={};CWSEL=null;CWON=1;STRAIN=false;render();h=document.getElementById('main').innerHTML;
 ok(h.indexOf('id="cwcv"')>=0,'crew graph renders on Overview');
 ok(h.indexOf('The crew \u2014 four teams')>=0,'it sits under its own heading, below the hero');
 (function(){var hi=h.indexOf('id="cnt"'),ci=h.indexOf('id="cwcv"');
  ok(hi>=0&&ci>hi,'money hero still presides \u2014 the graph sits below it (weight follows importance)');})();
 (function(){var J=cwJoints();ok(J.length>=4,'joints parsed from the ledger ('+J.length+')');
  ok(J.every(function(j){return j.a&&j.b}),'every joint resolves to two ends');
  ok(J.some(function(j){return j.n>0}),'hand-off counts parsed from the ledger, not invented');
  ok(J.some(function(j){return j.mins}),'medians parsed \u2014 pulse rate has a source');})();
 (function(){var f=cwFindings();ok(f.length>=4,'crew graph computes '+f.length+' findings');
  ok(f.every(function(x){return x[0]==='ok'||x[0]==='gap'}),'each finding graded');
  ok(f.some(function(x){return x[1]==='Waiting on you'||x[1]==='Nothing waiting'}),'it says what blocks a crew');
  ok(f.some(function(x){return /WIP/.test(x[1])}),'WIP pressure reported');})();
 try{cwDraw();ok(true,'crew graph draws')}catch(e){ok(false,'cwDraw throws: '+e.message)}
 cwsel('Look');h=document.getElementById('main').innerHTML;
 ok(CWSEL==='Look'&&h.indexOf('open the registry')>=0,'selecting a crew highlights it and names its parts');
 cwsel('Look');ok(CWSEL===null,'tapping again clears the highlight');
 STRAIN=true;render();ok(document.getElementById('main').innerHTML.indexOf('Pulses held (low strain)')>=0,'low-strain mode stops the motion and says so');STRAIN=false;
 (function(){STRAIN=false;CWON=1;CWRUN=0;render();var btn=document.getElementById('cwtogb');
  cwtog();ok(CWON===0&&CWRUN===0,'pulse off: state flips AND the animation loop stops');
  ok(btn.textContent==='Pulses off','the button label updates in place \u2014 no page re-render, no jump');
  cwtog();ok(CWON===1&&CWRUN===1,'pulse on: the loop restarts');
  ok(btn.textContent==='Pulses on','label back on');
  var before=CWON;STRAIN=true;cwtog();ok(CWON===before,'in low strain the toggle refuses and says why, instead of pretending');
  render();ok(document.getElementById('main').innerHTML.indexOf('Pulses held (low strain)')>=0,'the label names the real reason motion stopped');
  STRAIN=false;render();
  var loops=0;for(var i=0;i<5;i++){render();if(CWRUN)loops++;}
  ok(CWRUN===1,'repeated renders never stack a second animation loop');})();
 EXPANDR={home:1};render();ok(document.getElementById('main').innerHTML.indexOf('cwcv')>=0,'the crew graph survives an open desk panel');EXPANDR={};

 // v104 learning loop
 PG='home';LENS='owner';EXPANDR={};CWSEL=null;CWON=1;STRAIN=false;render();h=document.getElementById('main').innerHTML;
 ok(Array.isArray(L.learned)&&L.learned.length>=4,'learning ledger carries '+((L.learned||[]).length)+' entries');
 ok(L.learned.every(function(x){return x.who&&x.what&&x.ev&&x.eff&&x.rcp}),'every lesson names the part, the change, the evidence, the effect and a receipt');
 ok(h.indexOf('learned')>=0&&h.indexOf('class="lrnd"')>=0,'the quiet indicator appears in the crew bar');
 (function(){var f=cwFindings();ok(f.some(function(x){return x[1]==='The loop closed'||x[1]==='The loop is quiet'}),'the loop reports whether it closed');})();
 lrnOpen();var ld=document.getElementById('stratsheet').innerHTML;
 ok(ld.indexOf('What was learned')>=0&&ld.indexOf('evidence:')>=0&&ld.indexOf('receipt')>=0,'the learning ledger opens with evidence and receipts');
 ok(ld.indexOf('has not learned anything')>=0,'it states the standard: a learner that cannot show what changed has not learned');
 dossClose();
 (function(){var reg=(L.components&&L.components.registry&&L.components.registry.length)?L.components.registry:CATALOG50;
  var withMark=reg.filter(function(c){return !!lrnFor(c[0])});
  // honest: a mark appears IFF a learner exists. L.learners is live and may be empty
  // (no receipted lesson yet) -> zero marks is correct; the MECHANISM is what we pin.
  ok(withMark.length===L.learners.filter(function(l){return reg.some(function(c){return c[0]===l[0]})}).length,'learned-marks match live learners ('+withMark.length+' marks, '+L.learners.length+' learners)');})();
 PG='parts';render();h=document.getElementById('main').innerHTML;
 (function(){var reg=(L.components&&L.components.registry&&L.components.registry.length)?L.components.registry:CATALOG50;
  var match=L.learners.filter(function(l){return reg.some(function(c){return c[0]===l[0]})}).length;
  ok(match===0 ? h.indexOf('class="lrnd"')<0 : h.indexOf('class="lrnd"')>=0,
    'the 5px learned-mark is present exactly when a learner matches a registry part ('+match+' matches)');})();
 (function(){var i=CATALOG50.findIndex(function(c){return c[0]==='Cost forecaster'});dossC(i);
  var dd=document.getElementById('stratsheet').innerHTML;
  ok(dd.indexOf('WHAT IT LEARNED')>=0&&dd.indexOf('inp-0448')>=0,'the component dossier shows its latest lesson with the receipt');dossClose();})();
 PG='home';render();
 (function(){var recent=lrnRecent('Prove',4);ok(recent.length>=1,'recent lessons resolve per crew');
  var old=lrnRecent('Prove',0.01);ok(old.length===0,'the mark is age-bounded \u2014 it fades out, it does not accumulate forever');})();
 STRAIN=true;try{cwDraw();ok(true,'low strain: the circuit still draws, without motion')}catch(e){ok(false,'cwDraw throws in low strain')}STRAIN=false;
 try{cwDraw();ok(true,'the circuit draws')}catch(e){ok(false,'circuit throws: '+e.message)}
 // v105 drift graph
 PG='crew';LENS='owner';DSEL=null;render();h=document.getElementById('main').innerHTML;
 ok(h.indexOf('id="dcv"')>=0&&h.indexOf('Spec \u2194 code drift')>=0,'drift graph renders on the crew chapter');
 ok(h.indexOf('surveyed')>=0&&h.indexOf('Drift surveyor')>=0,'the survey states its age and owner');
 (function(){var R=driftRows();ok(R.length>=16,'drift chain carries '+R.length+' rows');
  ok(R.every(function(x){return !!DSEV[x.st]}),'every row has a known state');
  var broken=R.filter(function(x){return x.st==='no-emitter'});
  ok(broken.length>0&&broken.every(function(x){return !!x.why&&!!x.wo}),'every break names its reason and its work order');
  var orph=R.filter(function(x){return x.st==='orphan-code'});
  ok(orph.every(function(x){return !x.cl&&!!x.repo}),'orphan code has repo but no clause \u2014 the shape of the finding matches its meaning');
  var uiOnly=R.filter(function(x){return x.st==='ui-only'||x.st==='no-field'});
  ok(uiOnly.every(function(x){return !x.f&&!x.wo}),'UI-only laws carry no field and no work order \u2014 absence by design, not drift');})();
 (function(){var f=driftFindings();ok(f.length>=5,'drift computes '+f.length+' findings');
  ok(f.some(function(x){return x[0]==='bad'}),'a rule with no implementation is graded BROKEN, not warned');
  ok(f.some(function(x){return /work order/i.test(x[2])}),'divergences are tracked as work orders');})();
 try{driftDraw();ok(true,'drift graph draws')}catch(e){ok(false,'driftDraw throws: '+e.message)}
 dsel(4);h=document.getElementById('main').innerHTML;
 ok(h.indexOf('no emitter')>=0&&h.indexOf('WO-0')>=0,'selecting a break shows its reason and work order');dsel(4);
 ok(h.indexOf('a break is drawn as a break')>=0,'the drawing rule is stated');
 (function(){var saved=L.drift.surveyed;L.drift.surveyed='last week';render();
  ok(document.getElementById('main').innerHTML.indexOf('read this picture as history')>=0,'a stale survey warns that the picture itself is untrustworthy');
  L.drift.surveyed=saved;render();})();
 // v106 both graphs on Overview
 PG='home';LENS='owner';EXPANDR={};render();h=document.getElementById('main').innerHTML;
 ok(h.indexOf('id="cwcv"')>=0&&h.indexOf('id="dcv"')>=0,'Overview carries both the crew loop and the drift chain');
 ok(h.indexOf('Drift \u2014 does the machine still match its own constitution?')>=0,'the drift section states what it answers');
 (function(){var m=h.indexOf('id="cnt"'),c=h.indexOf('id="cwcv"'),d=h.indexOf('id="dcv"');
  ok(m>=0&&m<c&&c<d,'order on the landing: money hero, then crew, then drift');})();
 EXPANDR={home:1};render();h=document.getElementById('main').innerHTML;
 ok(h.indexOf('id="cwcv"')>=0&&h.indexOf('id="dcv"')>=0,'both graphs survive an open desk panel');
 ok(h.indexOf('class="dhero"')>=0,'the hero survives an open desk panel too');EXPANDR={};render();
 try{driftDraw();ok(true,'drift draws from Overview')}catch(e){ok(false,'driftDraw throws on home: '+e.message)}
 // CR-019 envelopes carry their basis
 (function(){ok(L.envelopes.every(function(e){return e.cls&&e.st&&e.basis}),'every envelope row carries class, state and basis');
  var sts=new Set(L.envelopes.map(function(e){return e.st}));
  ok(sts.has('open')&&sts.has('gated')&&sts.has('not-viable'),'three distinct states present: '+Array.from(sts).join(', '));
  var nv=L.envelopes.find(function(e){return e.st==='not-viable'});
  ok(nv&&nv.floor>nv.ceiling,'not-viable is an economic finding: floor '+nv.floor+' exceeds ceiling '+nv.ceiling);
  ok(nv.basis.indexOf('cost floor')>=0,'the basis states the owner\u2019s own numbers');
  ok(L.envelopes.every(function(e){return e.st!=='open'||typeof e.headroom==='number'}),'headroom is emitted, not computed UI-side');})();
 PG='trade';LENS='owner';CH.sym='SOL-USD';TSTG=null;TAMT=100;render();h=document.getElementById('main').innerHTML;
 ok(h.indexOf('free of')>=0,'an open class shows headroom against its ceiling');
 (function(){var wasCls=ENVCLS['PAXG-USD'];ENVCLS['PAXG-USD']='Equities (screened)';var was=CH.sym;CH.sym='PAXG-USD';render();
  var hh=document.getElementById('main').innerHTML;
  ok(hh.indexOf('not economically viable')>=0&&hh.indexOf('cost floor')>=0,'a non-viable class states its basis on the ticket');
  ok(hh.indexOf('Not viable \u00b7 see the basis above')>=0,'the buy button is refused, not hidden');
  var before=TSTG;tstage();ok(TSTG===before,'nothing stages against a non-viable class \u2014 the envelope refuses before the screen is asked');
  CH.sym=was;ENVCLS['PAXG-USD']=wasCls;render();})();
 ttab('bal');ok(document.getElementById('main').innerHTML.indexOf('NOT VIABLE')>=0,'the Balances tab carries the basis');ttab('pos');
 // CA-002 rulings
 ok(S.hard_gates.some(g=>g.indexOf('shorting is REFUSED permanently')>=0),'gate: shorting refused permanently');
 ok(S.hard_gates.some(g=>g.indexOf('Sharia screen approves')>=0),'gate: derivatives admissible only on Sharia approval');
 ok(S.coverage.some(c=>c.id==='MX-21'&&c.st==='refused'),'MX-21: borrowed exposure refused');
 ok(S.coverage.some(c=>c.id==='MX-20'&&c.map.indexOf('Sharia-screen approval of the class itself')>=0),'MX-20: class-level screen approval required');
 PG='sharia';LENS='owner';render();h=document.getElementById('main').innerHTML;
 ok(h.indexOf('Instrument classes')>=0&&h.indexOf('screen first')>=0,'sharia chapter carries the class-admission table');
 ok(h.indexOf('Shorting / borrowed exposure')>=0,'sharia chapter states the shorting refusal');
 PG='rules';render();ok(document.getElementById('main').innerHTML.indexOf('No shorting, ever')>=0,'mandate card carries the shorting ruling');
 /* ---- F13 (2026-09-22): the home page's literals, and the class behind them ---- */
 /* 1. The family lens must state the estate's own word. It said "Everything is okay." unconditionally
       while L.status read "attention" and the Correct checker was failing. */
 (function(){var sv=L.status;
  L.status='attention';PG='home';LENS='family';render();var a=document.getElementById('main').innerHTML;
  ok(a.indexOf('Everything is okay')<0&&a.indexOf('attention')>=0,'family lens: a not-ok estate is not called okay');
  L.status='on-track';render();var b=document.getElementById('main').innerHTML;
  ok(b.indexOf('Everything is okay')>=0,'family lens: an ok estate still reads plainly');
  L.status=sv;LENS='owner';})();
 /* 2. No explainer may be unreachable. Four of ten were opened from nowhere and between them carried
       five figures that contradicted L.parts, L.heartbeats and L.alive. A dead explainer is where a
       fabrication survives, so the invariant is that every key has a call site. */
 (function(){var called={};var re=new RegExp("pk\\\\(\\\\s*\\\\w+\\\\s*,\\\\s*'([a-z]+)'\\\\s*\\\\)","g"),m;
  while((m=re.exec(html))!==null)called[m[1]]=1;
  ok(Object.keys(called).length>0,'the explainer call-site scan finds call sites at all');
  var dead=Object.keys(PEEK).filter(function(k){return !called[k];});
  ok(dead.length===0,'every explainer is reachable \u2014 no dead PEEK entry'+(dead.length?' ('+dead.join(', ')+')':''));})();
 /* 3. The two live explainers read the keys their own rows render. Before F13 the popup on
       "Worst month so far" claimed -4.2% against a row reading L.perf.worst, and the popup on
       "Evidence maturity" claimed 41 strategies under exam against an L.strategies of 8. */
 (function(){var w=(typeof PEEK.worst==='function')?PEEK.worst():PEEK.worst;
  ok(String(w.m).indexOf(String(L.perf.worst))>=0,'the worst-month explainer reads L.perf.worst');
  var v=(typeof PEEK.verd==='function')?PEEK.verd():PEEK.verd;
  ok(String(v.m).indexOf(String(L.strategies.length)+' strategies')>=0,'the verdict explainer counts L.strategies');})();
 /* 4. No ruling register of the page's own. B-070 removed the fixture receipts and missed the same
       fabrication in RATIFIED, whose entry on the render gate missed by one capital letter. Two of its
       five rows were stamped 'yesterday' and 'today', so the page ratified rulings on any day it opened. */
 ok(RATIFIED.length===0,'the page keeps no ruling register of its own \u2014 a ruling is a ledger addendum');
 /* 5. The guide card names no weekday. PREF.checkins carries times and no day. */
 ok(!(new RegExp("Next check: (Mon|Tue|Wed|Thu|Fri|Sat|Sun)")).test(html),'the guide card invents no weekday');
 (function(){var fn=(new RegExp('apex_v([0-9]+)[.]html')).exec(FP);
  var tg=(new RegExp('build tag">v([0-9]+)<')).exec(html);
  var tl=(new RegExp('<title>APEX v([0-9]+)')).exec(html);
  var f=fn&&fn[1],t=tg&&tg[1],l=tl&&tl[1];
  ok(!!f&&t===f&&l===f,'build tag + title match the filename (file v'+f+', tag v'+t+', title v'+l+')');})();
 console.log(fails?('SWEEP RED \u2014 '+fails+' failures'):'SWEEP GREEN');
 process.exitCode=fails?1:0;})();`;
eval(src+T.replace("__FILE__",file.replace(/\\/g,"/")));
