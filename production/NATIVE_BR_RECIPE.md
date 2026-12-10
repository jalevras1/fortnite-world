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
