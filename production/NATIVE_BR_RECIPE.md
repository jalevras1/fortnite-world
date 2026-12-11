# Native Battle Royale device recipe: current Mountain Ridge settings

This is a lookup-only reference for the essential gameplay pass AFTER the separate Mountain Ridge baseline is verified playable. Use the latest private handoff and [current expansion runbook](../EXPANSION_RECOVERY_RUNBOOK.md) first. These are documented UI options, not an importable configuration; resolve installed editor labels once. The historical recipe below is NOT current authority.

| Check | Current settings / acceptance |
|---|---|
| Structure | Max Players 50, Free for All, one round, one life. Join in Progress Spectate; After Last Spawn Go To Spectating; Down But Not Out Off; manual respawn disabled; drop eliminated player's items. Last Standing Ends Game On for final BR. |
| Matchmaking | Party Choice or Private for authorized testing. Check matchmaking session cap and team count support the chosen 50-player FFA configuration; Minimum Players 1 and Overtime Player Target 1 if exposed for private entry; Auto Start Off and Force Start at Max Players Off where appropriate. One-player entry may instantly end a last-standing round; do not confuse this with a broken island. Test baseline entry separately from final BR end conditions. No permanent debug workaround or change to team mode. |
| Strict Zero Build | Allow Building None. Check Team Settings & Inventory, then Class Designer (class overrides team and island). Preserve pickaxe; no build grants, construction-enabling loot or flight. Allow Overshield On, Overshield Max 50, native recharge delay/rate (verify actual behavior; default documented delay 6.5s, rate 1/s, tune only if needed). Ordinary shield recharge is separate; do not inadvertently enable it. |
| Entry and locomotion | Spawn Location Sky if supported and safe; verify actual initial spawn above accessible land and equipped locker glider. Glider Redeploy is a separate option allowing repeated redeployment at height; do not enable unrestricted redeploy solely to make the initial glider work. Use approved native sprint/slide/mantle/swim/zipline settings; Player Flight Off. Check actual initial landing. |
| Starter equipment | Reuse ONE grant path: native Item Granter, enabled at game start, Receiving Players All, Grant on Game Start On, Keep All, approved pistol, correct initial/spare ammo, Remove Item On Grant No, Grant while offline No. If existing spawn-event grant is functional, preserve it instead of adding game-start grant. Check one pistol per actual participant per round; do not clear inventory or duplicate ammunition grants. |
| Vehicles | Identify actual spawner family; Sports Car and Pickup Truck expose Boost Enabled, SUV and Sedan expose their own boost/fuel options. Use a supported native type and actual fuel/boost settings. No custom boost system. Check safe road access and test one representative vehicle. |

## Native storm triage

One intentional Advanced Storm Controller, Generate Storm on Game Start Yes, Delay Time None (unless an intentional short deployment delay is needed), On Finish Behavior Stay for a persistent final hazard. Default Phase One Radius and Bounds Radius are 200m; measure candidate's actual playable footprint. Initial radius must encompass intended landing sites; for a rectangular centered footprint the farthest corner distance is sqrt((width/2)^2+(height/2)^2), but real playable land and actual center determine the setting. Bounds Radius is a movement bound, not the starting safe zone. Do not use old flat-island coordinates.

Use Custom Storm Phases=Yes only when needed for tuning; one beacon per intended unique phase. Phase 1 radius belongs to controller, not beacon. Beacon Wait Time and Resize Time control the transition out of that phase and are ignored on the final phase. Damage Level applies during waiting/travel. Movement Behavior Move to Beacon for an intentionally surveyed center, otherwise bounded random movement where safe. Avoid duplicate start event bindings. Choose actual supported time increments and terrain-accessible centers. Sample SIX-phase timing, not a fixed requirement or claimed test: phases 1–5 wait/resize in seconds 60/75, 35/60, 25/45, 20/30, 10/25 (total 385s, 6m25s before final phase, excluding controller delay). Scale up if traversal requires; use existing working phases rather than rebuild just to meet sample. Phase 6 final hazard stays; last-standing ends game. Verify countdown changes, circle shrink, storm damage, viable routes and final circle separately; a new phase may restart the timer normally. No custom storm code.

## Minimal live acceptance and delivery

Baseline gate remains separate and first. For expansion, perform one consolidated live session or owner test on matching frozen version where possible: spawn/pistol, attempted building, overshield, one chest and loot pickup, vehicle/mobility, storm countdown and damage; verify elimination/spectate/victory/reset with at least two eligible players if available. Editor test players can exercise some multiplayer mechanics but are not combat bots or real player testing; disable debug/test-player settings before delivery. Do not repeatedly cook just for screenshots; if not tested mark unknown. Protect independent editable source before consolidated private upload. Never alter original island or public-publish.

Sources (for concrete blockers only): https://dev.epicgames.com/documentation/fortnite/island-settings-in-unreal-editor-for-fortnite ; https://dev.epicgames.com/documentation/fortnite/using-team-settings-and-inventory-devices-in-fortnite-creative ; https://dev.epicgames.com/documentation/fortnite/using-class-designer-devices-in-fortnite-creative ; https://dev.epicgames.com/documentation/fortnite/using-item-granter-devices-in-fortnite-creative ; https://dev.epicgames.com/documentation/en-us/fortnite/using-advanced-storm-controller-devices-in-fortnite-creative ; https://dev.epicgames.com/documentation/en-us/fortnite/using-advanced-storm-controller-beacon-devices-in-fortnite-creative ; https://dev.epicgames.com/documentation/fortnite/using-sports-car-spawner-devices-in-fortnite-creative ; https://dev.epicgames.com/documentation/fortnite/using-pickup-truck-spawner-devices-in-fortnite-creative ; https://dev.epicgames.com/documentation/fortnite/multiplayer-previewing-in-unreal-editor-for-fortnite .

---

## HISTORICAL / INACTIVE: previous minimum-island recipe
The remainder is preserved for history only. Do not execute its old building settings, layout, storm defaults, deadline, or backup priority unless explicitly reauthorized.

# Native Battle Royale device recipe — final production
Use existing devices first; these are documented UI options, not an importable editor configuration. Check the actual editor and conflicts from team/class/round devices. Do not invent MCP methods or asset IDs.

## Essential configuration (priority order)
| Area | Proposed configuration | Acceptance |
|---|---|---|
| Island Settings / Structure | Max Players 50; Teams Free for All; Total Rounds 1 | Verify actual player cap; solo combat. |
| Matchmaking | Matchmaking Max Players Per Session 50 if exposed; Party Choice or Private; Minimum Players 1 and Overtime Player Target 1 where exposed; Auto Start Off for private manual start; Force Start at Max Players Off; do not force full lobby | Check party access and queue behavior. For solo access, verify pre-game entry and traversal where supported; one player may instantly win. Test a full BR round with two authorized human players if practical. |
| Spawning | Spawn Location Sky if supported by existing deployment; Spawn Limit 1; Join in Progress Spectate; After Last Spawn Go To Spectating | Initial spawn above valid land; no second life. If sky placement is invalid, use existing valid pads with supported deployment. |
| Eliminations | Down But Not Out Off; Eliminated Player's Items Drop; Allow Manual Respawning No | Combat, drop loot, spectators. |
| End condition | Last Standing Ends Game On; remove conflicting active end-game triggers only after checkpoint and review | Two-player minimum actual test when possible; last survivor wins. |
| Player | Glider Redeploy On if consistent with approved design; confirm equipped cosmetic and safe landing | Verify in game; do not claim locker cosmetic if untested. |
| Item Granter | Register existing approved standard pistol and appropriate ammo; Receiving Players All; Grant on Game Start On; do not duplicate existing grant path | Each player receives one intended starter set. |
| Loot | Reuse accessible native chests/spawners; Item Spawner Random Spawns Random, enabled at game start; populate weapon and healing/ammo pools; prefer no infinite farming | Use at least 50 useful initial weapon opportunities across existing and new clusters, plus supplies; check actual quantities. |
| Storm | One Advanced Storm Controller; Generate Storm on Game Start Yes; Storm Phases Default for supported shrinking behavior; Phase One Radius and Bounds Radius fit actual land/geometry | Avoid default 200 m bound by accident. Validate initial zone covers intended landing area and later safe circles remain playable; Use native default phases only; no custom beacons or custom storm code. For centered square footprints 1500/1250/1000m, theoretical minimum initial radius is 1061/884/708m respectively; round up to supported values and verify real land. Bounds Radius controls storm movement, not initial circle size. A single native Basic Storm Controller is a fallback if default advanced phases fail. |
| Building | Keep previously approved building/destruction settings if functional | No undocumented change from build to zero build. |

## Prefab search and batch
- Reuse existing complete structures. For gaps use actual native Content Browser results for town, cabin/forest, mountain/outpost, farm, ruins, crossing and coast; no new meshes or generated art.
- One complete prefab per missing POI before decoration, then loot clusters, then optional natural cover. Preserve fields/travel routes; do not place buildings in water or on steep slopes.
- production/compact_br_layouts.json contains three center-relative candidate sets; use only if helpful. Do not replace better existing terrain or POIs. Map 1500m, fallback 1250m or 1000m.
- If no working editor batch integration exists, reuse already built areas and native duplicated prefab instances; do not spend reset developing a new editor bridge.
- Freeze optional edits by minute 14 or earlier. Prioritize actual validated private version, source check-in and off-host backup where practical without delaying private play.
- Public GitHub repository: no account information, credentials, private island codes, proprietary asset binaries or private backup.

## Official references (verified Dec 10, 2026)
- https://dev.epicgames.com/documentation/fortnite/island-settings-in-unreal-editor-for-fortnite
- https://dev.epicgames.com/documentation/fortnite/using-item-granter-devices-in-fortnite-creative
- https://dev.epicgames.com/documentation/fortnite/using-item-spawner-devices-in-fortnite-creative
- https://dev.epicgames.com/documentation/en-us/fortnite/using-advanced-storm-controller-devices-in-fortnite-creative
- https://dev.epicgames.com/documentation/fortnite/publishing-projects-in-unreal-editor-for-fortnite
- https://dev.epicgames.com/documentation/fortnite/memory-management-in-unreal-editor-for-fortnite

## Release evidence (record locally/private, not public GitHub)
Actual map size / player cap / POIs / native devices / spawn / pistol / loot / storm / elimination / winner / reset / actual test player count / cook and memory result / private version code / Creator Portal presence / remote URC revision / independent backup verification / owner Fire Stick access / limitations. Mark untested explicitly. 

## Final priority override
Immediate private play only; no publication, enrollment, lock removal, marketing, or IARC work. No new custom gameplay, assets, effects, carrier, NPC or bot implementation. Native guards are NPCs, not lobby-fill players. Disable idle QA test players before final upload. Keep already validated native combat AI only if it does not delay delivery or conflict with last-standing. Use current BR locomotion where supported. Use native randomized chests and native spawners rather than custom loot code. Read FINAL_BR_RUNBOOK.md first.
