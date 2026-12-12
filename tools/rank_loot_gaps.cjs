// Optional offline planning, standard Node.js only, no editor/network access.
// Input: matching surveyRevision and routeSurveyRevision, nodes [unique string IDs],
// edges [[nodeID,nodeID,positive measured bidirectional walk distance in common units]],
// workingChestNodes [verified working chest locations], candidateNodes [pre-screened eligible sites],
// budget (0-100 approved replacement/surplus count), minSpacing (positive route distance).
// Missing edges are unknown, not proof of an inaccessible area. Never invent routes.
// Use only with an existing measured graph; do NOT build one solely for this helper.
// Private input/output outside public repo. No output authorizes an editor mutation.
// PowerShell: Get-Content -Raw <private-input.json> | node tools/rank_loot_gaps.cjs
"use strict";
function rankLoot(data) {
  const fail=m=>{throw new Error(m);};
  if(!data||typeof data.surveyRevision!=="string"||!data.surveyRevision||data.surveyRevision!==data.routeSurveyRevision)fail("Missing or mismatched measured survey revision");
  const {nodes,edges,workingChestNodes,candidateNodes,budget,minSpacing}=data;
  if(!Array.isArray(nodes)||nodes.length>20000||!Array.isArray(edges)||edges.length>100000||!Array.isArray(workingChestNodes)||!Array.isArray(candidateNodes))fail("Invalid or oversized graph");
  if(!Number.isSafeInteger(budget)||budget<0||budget>100||!Number.isFinite(minSpacing)||minSpacing<=0)fail("Invalid budget or minimum spacing");
  const index=new Map(),adj=nodes.map(()=>[]);
  nodes.forEach((id,i)=>{if(typeof id!=="string"||!id||index.has(id))fail("Invalid/duplicate node");index.set(id,i);});
  const resolve=id=>{if(!index.has(id))fail("Unknown node: "+String(id));return index.get(id);};
  for(const e of edges){
    if(!Array.isArray(e)||e.length!==3||!Number.isFinite(e[2])||e[2]<=0||e[2]>1e12)fail("Invalid measured route edge");
    const a=resolve(e[0]),b=resolve(e[1]);if(a===b)fail("Self edge");
    adj[a].push([b,e[2]]);adj[b].push([a,e[2]]);
  }
  const unique=(arr)=>{const set=new Set();for(const id of arr){const n=resolve(id);if(set.has(n))fail("Duplicate node reference");set.add(n);}return set;};
  const existing=unique(workingChestNodes), candidates=unique(candidateNodes);
  const distances=new Float64Array(nodes.length);distances.fill(Infinity);
  function propagate(sources){
    const heap=[];
    const push=(entry)=>{let i=heap.length;heap.push(entry);while(i>0){const p=(i-1)>>1;if(heap[p][0]<=entry[0])break;heap[i]=heap[p];i=p;}heap[i]=entry;};
    const pop=()=>{const top=heap[0],last=heap.pop();if(heap.length){let i=0;while(2*i+1<heap.length){let c=2*i+1;if(c+1<heap.length&&heap[c+1][0]<heap[c][0])c++;if(heap[c][0]>=last[0])break;heap[i]=heap[c];i=c;}heap[i]=last;}return top;};
    for(const s of sources){if(distances[s]>0){distances[s]=0;push([0,s]);}}
    while(heap.length){const [d,n]=pop();if(d!==distances[n])continue;for(const [next,w] of adj[n]){const nd=d+w;if(nd<distances[next]){distances[next]=nd;push([nd,next]);}}}
  }
  propagate(existing);
  const beforeUnreachable=Array.from(candidates).filter(n=>!Number.isFinite(distances[n])).length;
  const ranked=[];
  for(let k=0;k<budget;k++){
    let best=-1;
    for(const n of candidates){
      if(existing.has(n)||distances[n]<minSpacing)continue;
      if(best<0||distances[n]>distances[best]||(distances[n]===distances[best]&&nodes[n]<nodes[best]))best=n;
    }
    if(best<0)break;
    ranked.push({node:nodes[best],previousNearestRouteDistance:Number.isFinite(distances[best])?distances[best]:null,reason:Number.isFinite(distances[best])?"largest_measured_route_gap":"no_route_to_known_chest_in_supplied_graph"});
    candidates.delete(best);propagate([best]);
  }
  return {surveyRevision:data.surveyRevision,ranked,remainingCandidates:candidates.size,initialCandidatesWithoutRouteToKnownChest:beforeUnreachable,notice:"Planning only. Graph omissions can create false gaps. No suggested node authorizes placement, relocation, or removal; verify actual access, dry footprint, support, provenance, and loot functionality. Preserve required structure loot and use existing approved surplus/replacement budget."};
}
if(require.main===module){
 try{const data=JSON.parse(require("node:fs").readFileSync(0,"utf8").replace(/^\uFEFF/,""));process.stdout.write(JSON.stringify(rankLoot(data))+"\n");}
 catch(e){process.stderr.write("Loot planning refused: "+e.message+"\n");process.exitCode=1;}
}
module.exports={rankLoot};
