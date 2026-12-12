// Optional offline broad-phase helper. Node.js standard library only. No editor or network access.
// Input via stdin: surveyRevision, candidateSurveyRevision (matching measured terrain atlas identity),
// cellSize (positive, same measured units), exclusions [{kind:"water"|"unknown",bounds:[xmin,ymin,xmax,ymax]}],
// candidates [{id, bounds:[xmin,ymin,xmax,ymax],coverageVerified:true|false}].
// Bounds MUST conservatively enclose full projected footprints incl. overhang, water boundaries AND
// shoreline safety buffers; use multiple boxes for irregular shapes. Survey coverage is an upstream
// measured fact, not inferred here. Touching exclusion edges is blocked. No output authorizes edits.
// Run only if Node is already installed and no existing faster verified routine exists:
// Get-Content -Raw <private-input.json> | node tools/screen_placement.cjs
// Keep input/output private, outside this public repository.
"use strict";
function screen(input) {
  const fail = m => { throw new Error(m); };
  const box = (b, name) => {
    if (!Array.isArray(b) || b.length !== 4 || !b.every(Number.isFinite) || !(b[0] < b[2] && b[1] < b[3])) fail("Invalid positive-area box: " + name);
    return b;
  };
  if (!input || typeof input.surveyRevision !== "string" || !input.surveyRevision || input.surveyRevision !== input.candidateSurveyRevision) fail("Survey revision mismatch or missing");
  const size = input.cellSize;
  if (!Number.isFinite(size) || size <= 0) fail("cellSize must be positive in measured map units");
  if (!Array.isArray(input.exclusions) || !Array.isArray(input.candidates)) fail("Expected exclusions and candidates arrays");
  const ids = new Set();
  const masks = input.exclusions.map((m,i) => {
    if (!m || !["water","unknown"].includes(m.kind)) fail("Invalid exclusion kind at "+i);
    return {kind:m.kind, bounds:box(m.bounds,"exclusion "+i)};
  });
  const bins = new Map(), large = [];
  let refs=0;
  const span = b => b.map(v=>Math.floor(v/size));
  const safeSpan = s => s.every(Number.isSafeInteger) && (s[2]-s[0]+1)*(s[3]-s[1]+1)<=4096;
  const keys = function*(s) {for(let x=s[0];x<=s[2];x++)for(let y=s[1];y<=s[3];y++)yield x+","+y;};
  for(let i=0;i<masks.length;i++){
    const s=span(masks[i].bounds);
    const count=(s[2]-s[0]+1)*(s[3]-s[1]+1);
    if(!safeSpan(s)||refs+count>200000){large.push(i);continue;}
    for(const k of keys(s)){if(!bins.has(k))bins.set(k,[]);bins.get(k).push(i);}
    refs+=count;
  }
  const intersects=(a,b)=>a[0]<=b[2]&&a[2]>=b[0]&&a[1]<=b[3]&&a[3]>=b[1];
  const counts={blocked_water:0,blocked_unknown:0,needs_coverage:0,needs_exact_support:0};
  const results=input.candidates.map((c,i)=>{
    if(!c||typeof c.id!=="string"||!c.id||ids.has(c.id))fail("Missing/duplicate candidate ID at "+i);
    ids.add(c.id);
    const b=box(c.bounds,"candidate "+c.id), s=span(b);
    let indices;
    if(safeSpan(s)){indices=new Set(large);for(const k of keys(s))for(const j of bins.get(k)||[])indices.add(j);}
    else indices=masks.keys();
    let water=false,unknown=false;
    for(const j of indices){const m=masks[j];if(intersects(b,m.bounds)){if(m.kind==="water")water=true;else unknown=true;}}
    const status=water?"blocked_water":unknown?"blocked_unknown":c.coverageVerified!==true?"needs_coverage":"needs_exact_support";
    counts[status]++;
    return {id:c.id,status};
  });
  return {surveyRevision:input.surveyRevision,counts,results,notice:"Read-only broad-phase screening. No result authorizes placement or deletion; exact footprint, provenance, dry support, clearance and dependencies still require verification."};
}
if(require.main===module){
  try { const data=JSON.parse(require("node:fs").readFileSync(0,"utf8").replace(/^\uFEFF/,"")); process.stdout.write(JSON.stringify(screen(data))+"\n"); }
  catch(e){process.stderr.write("Screening refused: "+e.message+"\n");process.exitCode=1;}
}
module.exports={screen};
