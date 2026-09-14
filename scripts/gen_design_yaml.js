#!/usr/bin/env node
/* Generates design/apex_design.yaml FROM the oracle. Never hand-edit the YAML — regenerate it.
   Usage: node scripts/gen_design_yaml.js [oracle.html] > design/apex_design.yaml */
const fs=require('fs'),path=require('path');
const R=path.join(__dirname,'..');
const file=process.argv[2]||path.join(R,'ui','apex_v107.html');
const html=fs.readFileSync(file,'utf8');
const src=html.match(/\n<script>([\s\S]*)<\/script>/)[1];
const specRaw=(html.match(/<script type="application\/json" id="apex-spec">([\s\S]*?)<\/script>/)||[])[1]||'{}';
const elems={};
const fc=()=>{const f=()=>{};return{scale:f,setTransform:f,quadraticCurveTo:f,clearRect:f,beginPath:f,moveTo:f,lineTo:f,arc:f,stroke:f,fill:f,fillRect:f,strokeRect:f,closePath:f,setLineDash:f,fillText:f,save:f,restore:f,measureText:()=>({width:9}),createLinearGradient:()=>({addColorStop:f}),set strokeStyle(v){},set fillStyle(v){},set lineWidth(v){},set font(v){},set textAlign(v){},set textBaseline(v){},set globalAlpha(v){}};};
const fe=id=>({id,innerHTML:'',textContent:id==='apex-spec'?specRaw:'',style:{},classList:{add(){},remove(){},contains(){return false},toggle(){}},dataset:{},setAttribute(){},appendChild(){},querySelector:()=>null,querySelectorAll:()=>[],addEventListener(){},getBoundingClientRect:()=>({left:0,top:0,width:600}),remove(){},focus(){},contains(){return false},value:'',clientWidth:600,getContext:fc,width:0,height:0,tagName:'DIV'});
global.document={documentElement:{scrollHeight:800,dataset:{},style:{}},activeElement:null,getElementById:id=>elems[id]||(elems[id]=fe(id)),querySelector:()=>null,querySelectorAll:()=>[],addEventListener(){},createElement:t=>fe(t),body:Object.assign(fe('body'),{dataset:{}})};
global.window={addEventListener(){},devicePixelRatio:1,innerWidth:1400};
global.localStorage={getItem:()=>null,setItem(){},removeItem(){}};
global.matchMedia=()=>({matches:true});global.getComputedStyle=()=>({getPropertyValue:()=>'#888888'});
global.requestAnimationFrame=()=>{};global.performance={now:()=>0};global.innerWidth=1400;global.innerHeight=900;
global.setInterval=()=>{};global.setTimeout=()=>{};global.clearTimeout=()=>{};global.fetch=()=>Promise.reject(0);
eval(src+';global.__L=L;global.__S=spec72();global.__CL=(typeof CL9!=="undefined")?CL9:[];');
const L=__L,S=__S;
// quote unless the value is unambiguously plain: no colon-space, no leading indicator, no trailing space
const q=s=>{s=String(s).replace(/\r?\n/g,' ');
 const plain=/^[\w .,()\/&+'\u2192\u00b7-]*$/.test(s)&&!/^[\s>|*&!%@`#-]/.test(s)&&!/\s$/.test(s)&&s.length>0;
 return plain?s:JSON.stringify(s);};
const shape=(v,d)=>{
 if(v===null||v===undefined)return 'null';
 if(Array.isArray(v)){ if(!v.length)return 'array(empty)';
  const e=v[0];
  if(Array.isArray(e))return 'array<tuple['+e.length+']>';
  if(e&&typeof e==='object')return 'array<object{'+Object.keys(e).join(',')+'}>';
  return 'array<'+typeof e+'>';}
 if(typeof v==='object')return 'object{'+Object.keys(v).join(',')+'}';
 return typeof v;};
const CH={money:'home',status:'home',goal:'home',tasks:'home',changes:'home',heartbeats:'home',alive:'home',asOf:'all',tick:'all',perf:'analytics',
 positions:'trade',orders:'trade',fills:'trade',schedules:'trade',universe:'trade+look',envelopes:'trade+money',appgrid:'money',compliance:'trade+sharia',sharia:'sharia',
 components:'parts',parts:'parts',learners:'parts',lq:'parts',learned:'home+parts',checkers:'crew',joints:'crew+home',harmony:'crew',attest:'crew',authority:'crew',arch:'crew',drift:'home+crew',
 strategies:'strat',exams:'strat(shim)',sched:'strat',stress:'strat',tiers:'strat',trials:'rules',verdicts:'crew',nearmiss:'crew',loops:'analytics',latency:'analytics',alloc:'analytics',
 targeting:'look',buckets:'look',kk:'look',fabric:'look',edge:'edge',dataNeeds:'data',remedy:'data',gaps:'gaps',
 effects:'rules',escal:'rules',cal:'calendar',workorders:'work',wip:'work',runbooks:'work',recon:'settings',inbox:'feed'};
const OB={universe:'tradable derives from class admission (CA-001/CA-002); screen.pass===false ⇒ no order path in any view',
 schedules:'bounded standing authorisation: cap + count + expiry; re-screen each execution; pause-and-ask on screen fail or envelope breach (CR-006)',
 learned:'emit only with evidence, named downstream effect and receipt (CR-007)',
 drift:'non-aligned rows carry a reason and a filed work order; surveyed is a real walk timestamp (CR-008)',
 compliance:'cached verdicts are advisory; the live screen decides at order time (C-2.1)',
 envelopes:'server-enforced, not UI-enforced (MX-08); a UI-side envelope is a suggestion',
 positions:'mark values carry [SIM] until witnessed feeds (MX-10)',orders:'state is server-owned; VERIFIED only from venue confirmation'};
const out=[];
const p=(s)=>out.push(s);
p('# APEX design contract — GENERATED, do not hand-edit.');
p('# Source: '+path.basename(file)+' · regenerate: node scripts/gen_design_yaml.js > design/apex_design.yaml');
p('meta:');
p('  spec_version: '+q(S.version));
p('  contract_version: '+q(S.contract_version));
p('  generated_from: '+q(path.basename(file)));
p('  l_keys: '+Object.keys(L).length);
p('  coverage_rows: '+S.coverage.length);
p('  hard_gates: '+S.hard_gates.length);
p('');
p('transport:');
p('  poll: {method: GET, path: /l.json, cadence: "each tick (see charter D2)", merge: whole-object}');
p('  input: {method: POST, path: /input, appends: state/inputs.jsonl, returns: "{id, state: queued}"}');
p('  bind: 127.0.0.1');
p('  atomic_write: "state/L.json.tmp then os.replace()"');
p('  topics:');
S.event_bus.topics.forEach(t=>p('    - '+q(t)));
p('');
p('hard_gates:');
S.hard_gates.forEach(g=>p('  - '+q(g)));
p('');
p('ledger:   # every key the UI reads, its shape, the chapter that consumes it, and any emitter obligation');
Object.keys(L).sort().forEach(k=>{
 p('  '+k+':');
 p('    shape: '+q(shape(L[k])));
 p('    consumed_by: '+q(CH[k]||'(unmapped — flag in discovery)'));
 if(OB[k])p('    emitter_obligation: '+q(OB[k]));
 p('    source: null        # FILL: file/ledger in the backend that owns this');
 p('    status: unknown     # FILL: exists | derivable | missing | wrong-shape');
});
p('');
p('input_record:');
p('  fields: {id: string, requester: string, purpose: string, object: enum, payload: string, ts: iso8601, rev: bool, sim: bool}');
p('  objects:');
[...new Set((src.match(/sign\([^,]+,\s*'([a-z-\/]+)'\)/g)||[]).map(m=>(m.match(/'([a-z-\/]+)'\)$/)||[])[1]).filter(Boolean))].sort().forEach(o=>p('    - '+q(o)));
p('  step2: "hash chain (prev_hash, hash) + passkey signatures — MX-07"');
p('');
p('coverage:');
S.coverage.forEach(c=>{p('  - id: '+c.id);p('    status: '+c.st);p('    mechanism: '+q(c.m));p('    map: '+q(c.map));});
p('');
p('constitution:   # clause -> enforcing test; the drift graph joins these to repo artefacts');
__CL.forEach(c=>{p('  - id: '+q(c.id));p('    title: '+q(c.t));p('    state: '+q(c.st));p('    made_by: '+q(c.since));p('    enforced_by: '+q(c.enf||''));if(c.dep&&c.dep.length)p('    rests_on: ['+c.dep.join(', ')+']');});
p('');
p('acceptance:');
Object.keys(S.acceptance).forEach(k=>p('  '+k+': '+q(S.acceptance[k])));
console.log(out.join('\n'));
