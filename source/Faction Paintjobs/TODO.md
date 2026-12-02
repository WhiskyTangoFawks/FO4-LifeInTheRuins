# TODO

- Manual patch, maybe: these items' records name only some of their materials, so their own paintjobs read as changing nothing and fold into the "no paint": `0ArmorReduxHelmet` (ReduxRanger.esp), `AR_Armor_Enclave_UnderArmor` (AmericaRising2.esm), `CROSSweap_Bal` (CROSS_BreakActionLaser.esp), `Mauser` (LunarArsenal.esp), `ccFSVFO4007_DecapitalistHelmet_NonPA` (ccFSVFO4007-Halloween.esl).
- Material paths that name no file: research whether they are a problem in game before fixing any.
- In game: does a material swap need the material's extension to match?
- In game: does a faction wrapper's keyword reach the items of the list it holds? Each list a wrapper holds already carries another faction's keyword: which one picks the item's template?
- In game: a faction's keyword joins the filter keywords some lists already carry, such as armor weights and power armor linings, at vanilla's chance for a list's only keyword. Does the game apply each keyword, or pick one by chance?
- In game: does a template keep working with as many child templates as the patch makes? The T-60 torso has the most.
- Power armor, before ticket 7: vanilla puts materials and paints on one slot. A material carries stats, such as Titanium Plating. A paint distributed to a piece takes the place of its material. Paints with combat stats, such as the Enclave, Institute, Military and Children of Atom paints, are no paintjobs, so the patch never distributes them. Decide: keep the vanilla slot, or split materials onto a slot of their own by rule, as Power Armor Materials AND Paints (PAMAP) does.
- After v1: crafting a faction's paintjob needs a quest stage.
