# TODO

## Questions

- [ ] The Nexus mod ID, for the specification's summary.
- [ ] Recipe tiers are two, epic and non-epic. What each tier's recipe asks: components, perks.
- [ ] The order of the principles, which ranks them.
- [ ] Whether Some Assembly Required's frames need handling.
- [ ] Prior art: CC PaintJob Distribution (Nexus 35458) and Immersive Paintjob Unlocks (Nexus 70966) were installed, then removed. Built on, or rejected and why? The answers go in `references.md`.

## Plans

- [ ] The first build distributes paintjobs, power armor sets and material fit. Recipe alignment and loose mods (player stories 9 and 10, modlist author story 7) are the next step.
- [ ] Publish on Faction Paintjob Distributor's Nexus page once the rules stand without LitR's specifics.
- [ ] The plugin source still builds `FactionPaintjobs.esp` and nine hand-made replacers. `FactionPaintjobs.esp` goes, and each replacer becomes a build of the cleanup script on its author's plugin. Clothing Color Variety's plugin masters `ArmorKeywords.esm`, which LitR does not load. Gunmetal Armor Skins' author plugin is not installed.
- [ ] Material fit reads each model's materials from its record's model data. Read the `.nif` the game loads only if the build report shows that data missing or stale where it matters (Modbench #2448, #2449). Known gaps: the robot armor's models list no materials, and 35 weapons showed none.

## Later

- [ ] Palette recolouring as a future project: a greyscale diffuse with "Grayscale to Palette" in the BGSM and one palette row per colourway, chosen by `fColorRemappingIndex` on the OMOD or a material swap's Color Remapping Index (https://fallout.wiki/wiki/Resource:Using_pallettes_for_recoloring_in_Fallout_4). Vanilla uses it (`14FBCC` CombatArmorBoSDecalAndColor at 0.33, `197E04` PA_T51_Material_Military at 0.9). Fits flat and few-tone paints, not camouflage patterns.
