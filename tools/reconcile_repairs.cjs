// Optional read-only audit of existing private repair ledger, no editor/network access.
// Use a matching saved revision for all three revision fields. expectedIds = all confirmed added
// IDs to reconcile including newly added replacements, removed IDs and unresolved IDs; currentIds
// = independently read-back current confirmed added IDs in scope, NOT a copy of ledger rows.
// Use one identity level per run (actors OR assemblies), not both; preserve child checks separately.
// InventoryCoverageVerified is an upstream measured fact, not inferred by this helper.
// Ledger statuses: unchanged, corrected, relocated, removed, blocked, pending.
// editorVerified:true requires actual saved physical/configuration evidence for retained actors.
// A replacement is separate old removed ID + new verified ID; never silently omit the old actor.
// Only if Node already installed and existing private routine insufficient:
// Get-Content -Raw <private-input.json> | node tools/reconcile_repairs.cjs
// All input/output remains private, outside public GitHub.
"use strict";
function reconcile(input) {
  const fail=m=>{throw new Error(m);};
  if(!input || typeof input.revision!=="string" || !input.revision.trim() || input.revision!==input.inventoryRevision || input.revision!==input.ledgerRevision)fail("Matching saved revision, inventoryRevision and ledgerRevision required");
  const idSet=(arr,name)=>{
    if(!Array.isArray(arr))fail(name+" must be an array");
    const set=new Set();
    for(const id of arr){if(typeof id!=="string"||!id.trim()||set.has(id))fail("Missing or duplicate ID in "+name);set.add(id);}
    return set;
  };
  const expected=idSet(input.expectedIds,"expectedIds");
  const current=idSet(input.currentIds,"currentIds");
  if(!Array.isArray(input.ledger))fail("ledger must be an array");
  const states=["unchanged","corrected","relocated","removed","blocked","pending"];
  const counts=Object.fromEntries(states.map(s=>[s,0]));
  const seen=new Set(), issues=[], unresolved=[];
  for(const row of input.ledger){
    if(!row||typeof row.id!=="string"||!row.id.trim()||seen.has(row.id)||!states.includes(row.status))fail("Invalid or duplicate ledger row");
    seen.add(row.id);counts[row.status]++;
    if(!expected.has(row.id))issues.push({id:row.id,issue:"unexpected_ledger_id"});
    if(row.status==="removed"&&current.has(row.id))issues.push({id:row.id,issue:"removed_still_present"});
    if(["unchanged","corrected","relocated"].includes(row.status)){
      if(!current.has(row.id))issues.push({id:row.id,issue:"retained_missing"});
      if(row.editorVerified!==true)issues.push({id:row.id,issue:"missing_editor_evidence"});
    }
    if(row.status==="pending"||row.status==="blocked")unresolved.push(row.id);
  }
  for(const id of expected)if(!seen.has(id))issues.push({id,issue:"missing_ledger_row"});
  for(const id of current)if(!expected.has(id))issues.push({id,issue:"unexpected_current_id"});
  const coverageVerified=input.inventoryCoverageVerified===true;
  return {revision:input.revision,counts,expectedCount:expected.size,currentCount:current.size,coverageVerified,issues,unresolved,ledgerReconciled:coverageVerified&&issues.length===0&&unresolved.length===0,notice:"Checks supplied records only. Does not verify actual editor state, provenance, physical support, complete survey, runtime behavior, or authorize edits."};
}
if(require.main===module){
  try {const input=JSON.parse(require("node:fs").readFileSync(0,"utf8").replace(/^\uFEFF/,""));process.stdout.write(JSON.stringify(reconcile(input))+"\n");}
  catch(e){process.stderr.write("Audit refused: "+e.message+"\n");process.exitCode=1;}
}
module.exports={reconcile};
