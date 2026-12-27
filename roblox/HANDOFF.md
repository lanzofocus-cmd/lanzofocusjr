# Salvage Isles: handoff (27 Dec 2026, after v10)

## Game
Roblox tropical salvage game. Loop: explore, dive, salvage, restore, display or sell, upgrade, go deeper.
Style: polished, colorful tropical adventure (navy panels, wood rims, turquoise, gold), based on my reference boards.

## How we work
I paste scripts into the Studio **Command Bar** while stopped, then press Play. One file per paste, real working features, not previews.
The assistant can't open or test Studio. Files are in the GitHub repo `lanzofocus-cmd/lanzofocusjr`, folder `roblox/`,
branch `claude/blissful-cerf-smv0yf`. Scripts older than v9 are NOT in the repo: their source exists only in my Studio place.

## Scripts, in order
1. ALL_IN_ONE: HUD and inventory (v2), five tools and boat (v3), bigger ocean and collision repair (v5), diving, oxygen and salvage (v4), shipwreck (v6)
2. ShipBattle: two ships fight, loser sinks, loot floats 60 s
3. Fix_v7: sink underwater, bag 10/15/20/30, sell and upgrade counters
4. BagFix_v8: item names with spaces failed to save
5. Fix_v9_Hover: stay still underwater. Replaces SalvageIsles_Sink. Space up, C down, or look and swim
6. Audit_and_Backup: report in ServerStorage > SI_AUDIT, script copies in SI_Backup_<time>. Changes nothing else
7. WorldLife_v10: visual layer only (see below)

(I may not have run every file.) **None of v8, v9, the audit or v10 is confirmed in Studio yet.** v9, audit and v10 passed a Roblox API type check only.

## Key objects
- ServerScriptService: SalvageIsles_Server, _DiveSalvage, _WreckLoot, _ShipBattle, _Bag
- StarterPlayerScripts: SalvageIslesUI folder, SalvageIsles_Sink (v9), SalvageIsles_Life (v10)
- Workspace: SI_BoatSpawn, SI_Wreck, SI_SalvageSpots, SI_SellCounter, SI_UpgradeCounter
- Client-only while playing: Workspace.SI_LifeEffects, Lighting.SI_LifeGrade
- Player attributes: Item_<NameNoSpaces>, Value_<NameNoSpaces>, Coins, BagMax, Oxygen, Depth, DepthZone, SI_Msg

## What v10 adds
Fish schools that flee, birds, drifting particles, breath bubbles, water-entry splash, boat wake, color by depth, sparkle and ping
when an Item_ attribute goes up, swaying leaves/seaweed (only anchored, non-collidable parts named leaf, leaves, frond, grass, fern,
bush, seaweed, kelp, seagrass), wind and wave settings. Fewer effects on mobile.
Remove: delete SalvageIsles_Life. Old wave/wind values are printed in Output at install.

## Master directive status (my full spec: "Advanced Development Master Directive")
Work order: audit > map scale, terrain, collisions > visual benchmark > environment > salvage and loot > diving and boats > UI > animation, audio, VFX > optimize and QA.
Rules: inspect first, keep working systems, back up, upgrade the existing UI instead of replacing it, no duplicate systems, no "soon" buttons, never claim Studio testing that didn't happen.

| Area | Status |
|---|---|
| 1. Audit | Script written, **waiting for my report** |
| 2. Map scale, terrain, collisions | Not started, needs the audit's terrain map |
| 3. Visual benchmark | Not started (only depth colors exist, in v10) |
| 4. Environment | Started in v10. Missing: shore foam, ropes, flags, wreck debris, silhouettes, caves |
| 5. Five tools and loot | Older versions exist, not reviewed |
| 6. Diving and boats | v9 hover done, rest not reviewed |
| 7. UI and animation | Not started |
| 8. Audio | Only splash and collect sounds. Ambience needs sound IDs chosen in the Creator Store |
| 9. Performance and QA | Not started |

## Next
1. File > Save a copy of the place. Run Audit_and_Backup, paste every Report page into the chat
2. Install v9 and v10, press Play. Check: hover holds depth; collect > bag > sell > upgrade works; no red errors in Output
3. From the audit: repair collisions, floating objects and duplicate scripts, then expand the island, ocean and trench
4. Review the five tools, loot and boats using the real source
5. Saving (coins and loot reset on leave)
6. Shop, collection journal, oxygen upgrades, then UI animation and ambient audio
