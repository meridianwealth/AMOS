// Chapter 08 · Compliance — extracted VERBATIM from apex_v107 (Phase 6
// fragility spike). The chapter's view and its own composition wrappers
// live here as one module; it assigns the global the classic dispatch
// calls. Modules run deferred, after the classic scripts define the
// helpers (GH, row, aisle, modHead) this body references.
function vSharia(){const sh=L.sharia;return `
 ${B67('<b>Sharia</b> · the mechanism, not just the counts — five steps, four shelves, one conveyor')}
 ${GH('The five steps — including purification')}
 <div class="grp">${sh.steps.map(t=>row(t[0],t[1])).join('')}</div>
 ${GH('The four shelves')}
 <div class="grp">${sh.shelves.map(x=>row(x[0],null,x[1],x[0].includes('Failed')?'dn':x[0].includes('Pending')?'wa':'up')).join('')}</div>
 ${GH('The override — asymmetric by design')}
 <div class="grp">${row('Stricter · passing · never',sh.override)}
 <div style="padding:0 16px 12px"><button class="btn t s" onclick="const id=sign('Override: instrument moved to stricter shelf','sharia-override');moment('Stricter — done, signed '+id+'. No reference needed in this direction.')">Move one stricter — one tap</button></div></div>
 ${GH('Dossier queue — and the futures conveyor (item 50)')}
 <div class="grp">${row('Queue state',sh.dossiers,'2 queued','wa')}
 ${row('Contract MGC-Z6 — dossier ready','the three R-CL-21 conditions hold · awaits one word','awaits',null,`onclick="const id=sign('Confirmed: futures contract MGC-Z6 — per-contract, R-CL-21 conditions verified','futures-conveyor');moment('One word given — the conveyor moves · '+id)"`)}
 ${row('Gate holder',sh.transfer)}</div>
 ${GH('Purification ledger')}
 <div class="grp">${sh.purif.map(x=>row(x[0],x[1])).join('')}</div>${GH('Instrument classes \u2014 what may be admitted at all')}
 <div class="grp">${row('Spot, cash-settled','admitted \u00b7 screened on touch, every order','\u2713 admitted','up')}${row('Unleveraged derivatives','CA-002: admissible ONLY where the screen approves the CLASS itself \u2014 not merely its underlying \u00b7 then adapter, witnesses, kill path, signed CR \u00b7 always 1\u00d7','screen first','wa')}${row('Leveraged or inverse wrappers','refused, constitutionally \u2014 exposure may never exceed committed capital','\u2717 refused','dn')}${row('Shorting / borrowed exposure','refused, constitutionally (CA-002) \u2014 in every wrapper, permanently','\u2717 refused','dn')}${NOTE('A class is not a company. The screen answers on the instrument class first \u2014 its structure, its settlement, what it obliges \u2014 and only then on each instrument at the moment of every touch.')}</div>
 `;}

/* ---- item 19 · Calendar ---- */

vSharia=(f=>function(){return f()+aisle(['purification']);})(vSharia);
vSharia=(f=>function(){return modHead('sharia')+f();})(vSharia);
window.vSharia = vSharia;
