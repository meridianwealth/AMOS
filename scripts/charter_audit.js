#!/usr/bin/env node
/* Charter ↔ design audit. Proves the charter describes the oracle it ships with.
   Usage: node scripts/charter_audit.js [oracle.html]   Exit 1 on any FAIL. */
const fs=require('fs'),path=require('path');
const R=path.join(__dirname,'..');
const file=process.argv[2]||path.join(R,'ui','apex_v107.html');
const html=fs.readFileSync(file,'utf8');
const src=html.match(/\n<script>([\s\S]*)<\/script>/)[1];
const specRaw=(html.match(/<script type="application\/json" id="apex-spec">([\s\S]*?)<\/script>/)||[])[1]||'{}';
let fails=0;const ok=(c,m)=>{console.log((c?'PASS  ':'FAIL  ')+m);if(!c)fails++;};
const rd=p=>{try{return fs.readFileSync(path.join(R,p),'utf8')}catch(e){return ''}};
// evaluate the oracle to get the real L
const elems={};
const fc=()=>{const f=()=>{};return{scale:f,setTransform:f,quadraticCurveTo:f,clearRect:f,beginPath:f,moveTo:f,lineTo:f,arc:f,stroke:f,fill:f,fillRect:f,strokeRect:f,closePath:f,setLineDash:f,fillText:f,save:f,restore:f,measureText:()=>({width:9}),createLinearGradient:()=>({addColorStop:f}),set strokeStyle(v){},set fillStyle(v){},set lineWidth(v){},set font(v){},set textAlign(v){},set textBaseline(v){},set globalAlpha(v){}};};
const fe=id=>({id,innerHTML:'',textContent:id==='apex-spec'?specRaw:'',style:{},classList:{add(){},remove(){},contains(){return false},toggle(){}},dataset:{},setAttribute(){},appendChild(){},querySelector:()=>null,querySelectorAll:()=>[],addEventListener(){},getBoundingClientRect:()=>({left:0,top:0,width:600}),remove(){},focus(){},contains(){return false},value:'',clientWidth:600,getContext:fc,width:0,height:0,tagName:'DIV'});
global.document={documentElement:{scrollHeight:800,dataset:{},style:{}},activeElement:null,getElementById:id=>elems[id]||(elems[id]=fe(id)),querySelector:()=>null,querySelectorAll:()=>[],addEventListener(){},createElement:t=>fe(t),body:Object.assign(fe('body'),{dataset:{}})};
global.window={addEventListener(){},devicePixelRatio:1,innerWidth:1400};
global.localStorage={getItem:()=>null,setItem(){},removeItem(){}};
global.matchMedia=()=>({matches:true});global.getComputedStyle=()=>({getPropertyValue:()=>'#888888'});
global.requestAnimationFrame=()=>{};global.performance={now:()=>0};global.innerWidth=1400;global.innerHeight=900;
global.setInterval=()=>{};global.setTimeout=()=>{};global.clearTimeout=()=>{};global.fetch=()=>Promise.reject(0);
eval(src+';global.__L=L;global.__S=spec72();');
const keys=Object.keys(__L).sort(), S=__S;
const ws=rd('contract/WORKSHEET.md'), skill=rd('.claude/skills/apex-contract/SKILL.md'),
      ch=rd('CHARTER.md'), cl=rd('CLAUDE.md'), fs1=rd('FIRST_SESSIONS.md'),
      ex=rd('scripts/extract_contract.spec.md'), sw=rd('scripts/sweep.js'), set=rd('settings.example.json');
const has=(t,k)=>new RegExp('(^|[^\\w-])'+k.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')+'([^\\w-]|$)').test(t);
// 1 · every emitted key has a worksheet row and a skill census entry
const mw=keys.filter(k=>!has(ws,k)), ms=keys.filter(k=>!has(skill,k));
ok(mw.length===0,'every emitted L key ('+keys.length+') has a worksheet row'+(mw.length?' — MISSING: '+mw.join(' '):''));
ok(ms.length===0,'every emitted L key is in the skill census'+(ms.length?' — MISSING: '+ms.join(' '):''));
// 2 · contract version agrees everywhere it is written down
const v=S.contract_version;
ok(skill.indexOf(v)>=0,'skill states the current contract version ('+v+')');
ok(ws.indexOf(v)>=0,'worksheet states the current contract version');
ok(sw.indexOf("contract_version==='"+v+"'")>=0,'sweep asserts the current contract version');
// 3 · key count claims are not stale
const claimed=(skill.match(/(\d+)\s+top-level keys/)||[])[1];
ok(claimed&&+claimed===keys.length,'skill key count matches reality ('+claimed+' vs '+keys.length+')');
const fsClaim=(fs1.match(/all (\d+) keys/)||[])[1];
ok(!fsClaim||+fsClaim===keys.length,'session prompt key count matches reality ('+fsClaim+' vs '+keys.length+')');
// 4 · sweep count claims are not stale
const swCount=(sw.match(/ok\(/g)||[]).length;
[['CHARTER.md',ch],['FIRST_SESSIONS.md',fs1],['skill',skill]].forEach(([n,t])=>{
 const m=t.match(/(\d{2,4})\s+checks/);
 ok(!m||Math.abs(+m[1]-swCount)<=40,n+' cites a plausible sweep size ('+(m?m[1]:'n/a')+' vs ~'+swCount+' assertions)');});
// 5 · every backend obligation row in the spec is named somewhere in the charter
const obligations=S.coverage.filter(c=>c.st==='spec');
const missObl=obligations.filter(c=>!(has(ch,c.id)||has(skill,c.id)||has(ws,c.id)||has(fs1,c.id)));
ok(missObl.length===0,'every backend obligation (st=spec) appears in the charter'+(missObl.length?' — MISSING: '+missObl.map(c=>c.id).join(' '):''));
// 6 · every change record is indexed in CHARTER.md
const files=fs.readdirSync(path.join(R,'contract','changes')).filter(f=>/\.md$/.test(f)).map(f=>f.replace('.md',''));
const missCR=files.filter(f=>ch.indexOf(f)<0);
ok(missCR.length===0,'every CR/CA is indexed in CHARTER.md'+(missCR.length?' — MISSING: '+missCR.join(' '):''));
// 7 · oracle filename references are current everywhere
const me=path.basename(file);
const stale=[['CHARTER.md',ch],['CLAUDE.md',cl],['FIRST_SESSIONS.md',fs1],['extractor spec',ex],['skill',skill],['sweep',sw]]
 .filter(([n,t])=>/apex_v\d+\.html/.test(t)&&(t.match(/apex_v\d+\.html/g)||[]).some(x=>x!==me));
ok(stale.length===0,'no charter file references a superseded oracle'+(stale.length?' — STALE: '+stale.map(x=>x[0]).join(', '):''));
// 8 · the input object enum covers what the UI actually posts
const objs=[...new Set((src.match(/sign\([^,]+,\s*'([a-z-\/]+)'\)/g)||[]).map(m=>(m.match(/'([a-z-\/]+)'\)$/)||[])[1]).filter(Boolean))];
const missObj=objs.filter(o=>skill.indexOf(o)<0);
ok(missObj.length===0,'skill input enum covers every object the UI posts ('+objs.length+')'+(missObj.length?' — MISSING: '+missObj.join(' '):''));
// 9 · the hook still guards contract/ and the validator still runs at Stop
ok(/contract\//.test(set)&&/PreToolUse/.test(set),'settings hook still blocks writes to contract/');
ok(/check_contract/.test(set),'settings hook still runs the validator at Stop');
// 10 · definition of done names both gates
ok(/sweep\.js/.test(ch)&&/check_contract/.test(ch),'definition of done names both the schema validator and the sweep');
// 11 · the four behaviour laws are present
['derived','bounded','learning','synthetic'].forEach(w=>ok(new RegExp(w,'i').test(ch),'charter law mentions "'+w+'"'));
// 12 · things that are empty BY DESIGN, flagged not failed
['contract/ORPHANS.md'].forEach(p2=>{const t=rd(p2);console.log((t.split('\n').filter(l=>/^\|/.test(l)).length>2?'PASS  ':'note  ')+p2+' is '+(t?'present':'missing')+' (filled by Session 1 — empty is expected)');});
console.log(fails?('AUDIT RED — '+fails+' failures'):'AUDIT GREEN');
process.exitCode=fails?1:0;
