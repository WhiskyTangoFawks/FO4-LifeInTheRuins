# Algorithm

Each build reads the load order without the patch, and writes the whole patch again.

## Framework

One table drives the build: for each item, the paintjobs it gets. Each stage builds that table or derives from it. Numbers in brackets are the principles each stage serves.

1. Read: the load order without the patch, and the configuration. (1)
2. Match: for each item, every paintjob that fits it. (2)
3. Choose: for each item, one slot per material and one paintjob per visible result. This is the table. (3, 6)
4. Key: one keyword per group of paintjobs that go to the same items. (4, 5)
5. Classify: each paintjob's tier or factions. (9)
6. Distribute: templates and mod collections on items, faction keywords on leveled lists, faction copies of borrowed lists, and power armor sets. (7, 8)
7. Write: the overrides and the new records. (10)

Stages 2 to 5 compute tables and write nothing. Stages 6 and 7 turn the tables into records.

## Principles

1. The patch assumes each paint mod follows the Creation Club model: paintjobs and their recipes, overriding nothing it does not own. Aligning a mod that deviates is the modlist's work, not the patch's.
2. A paintjob fits an item if the item takes it the way the author made it, or if the item uses a material the paintjob swaps.
3. Each item gets one paintjob per visible result. If two paintjobs make the item look the same, it gets one. If one does what another does and more, the lesser one goes.
4. The workbench and the world draw on the same paintjobs for each item. The world uses those a tier or faction claims; the rest are craft only, and the build lists them.
5. Paintjobs that go to exactly the same items share one new keyword. These are the only keywords the patch adds to items, and each unlocks only its own paintjobs.
6. On one item, no two slots change the same material.
7. Distribution goes through each item's object templates. Items are never copied.
8. A suit of power armor wears one paintjob on every piece.
9. A tier or faction claims paintjobs by words in their names. A paintjob a faction claims is never a default or epic paintjob.
10. A save keeps only the OMODs attached to an item. Everything the patch makes can change from build to build.

## Detail

### Paintjobs and items

A paintjob is an OMOD that changes how an item looks only by material swap or colour remap. It attaches no model and changes no combat stat. A recipe makes it. The patch leaves every other OMOD alone. The configuration lists the combat stats, such as armor rating, resistances, health, damage and accuracy. A set bonus is no combat stat. The configuration lists the slots that hold upgrades, such as power armor linings. An OMOD on one is no paintjob. A "no paint" is an OMOD on a paintjob's slot that changes nothing. It clears the slot.

An item is a playable weapon or armor with no template, that something in the game places or crafts.

### Fit (2)

- By author: the item has the paintjob's slot and all of its target keywords. The item's slots and keywords are its own, plus those that the OMODs of its default template add.
- By material: the item uses a material that the paintjob swaps. The item's materials are those of its own models, armatures included, and of the OMODs on its body slots in any of its templates. The configuration lists the body slots: the item's main parts, such as receiver, barrel and grip.

Materials compare by folder and name, ignoring case.

### Slots (6)

Separate slots let changes stack, such as a wood paintjob and a metal one. When two slots change the same material on an item, the item keeps one: the slot its author made fit, else the one with more paintjobs on the item. Paintjobs keep their authors' slots.

An item takes a slot only where one of its paintjobs changes how it looks. Each slot an item takes has a "no paint". A "no paint" fits every item that takes its slot. For a slot with none, the patch makes one.

### Choosing an item's paintjobs (3)

Compare paintjobs by what they do to this item: their swaps for the materials it has, their colour remap, and their other effects. Replacements compare by path, ignoring case. For an item whose records name none of its materials, compare all their swaps. When two do the same, keep the one that loads earliest, so the same paintjob wins on every item. A paintjob goes when another on the same slot makes the same replacements on this item, and more, with the same other effects. A "no paint" never goes.

### Keywords (5)

A paintjob's target keywords must all be on an item, so one keyword cannot reach only some of the items that carry it. A keyword per group of items solves this. The patch replaces each paintjob's target keywords with its group's keyword, and adds each item's group keywords to it. A paintjob that no item gets has its recipe switched off.

### Templates (7)

- An item with no object template gets an empty default one.
- The default tier also claims each "no paint", so gear can spawn plain. A faction's words never claim a "no paint".
- Default paintjobs go into the item's base templates. An OMOD the author put there stays, unless the default paintjobs include it.
- Faction and epic paintjobs go into a child template of each base template, tagged with the faction's keyword or `if_Epic_Restricted`. A template that already carries that keyword takes them instead. A child never paints over a template whose purpose is to set how the item looks, such as a Brotherhood rank's.
- A leveled list that carries a faction's keyword spawns the item with that faction's paintjobs. A faction's paintjobs go only to items its lists spawn. Epic paintjobs go to every item, as the game gives legendary gear the epic keyword.
- Each template slot holds a mod collection, from which the game picks one paintjob.

### Faction membership

A leveled list named for unique items belongs to the epic tier. Another list belongs to the first faction whose words its name holds. The patch adds the epic or faction keyword to a list only where the list spawns an item with one of that tier's or faction's paintjobs. A list of a tier or faction that holds another faction's list holds its own copy of it, as an NPC's borrowed list is copied below. A suit belongs to the faction whose NPCs stand in its furniture, and a set list never belongs to a faction by its name. Furniture that several factions' NPCs use gets a copy per faction. A suit no faction's NPC uses stays default. A list that belongs to no faction stays default.

A faction's NPCs are those in its game factions, which the configuration lists. An NPC in the game factions of several belongs to the first. When a faction's NPC takes gear from a list that belongs to another faction, as the Nuka-World gangs take raider lists, the patch gives the NPC's faction a copy of the borrowed list that carries its keyword. Each list in the borrowed list that carries another faction's keyword, or holds one that does, gets a copy too, without that keyword. A faction's NPC never takes gear through another faction's keyword: each list on the way that carries one, or holds one that does, gets a copy without it. A copy carries the faction's keyword only where it spawns an item with one of the faction's paintjobs, and the faction's paintjobs then go to the items it spawns. The record that names the borrowed list, an outfit or the NPC, then names the copy. An outfit or NPC that other NPCs share gets a copy per faction.

### Power armor (8)

Each paintjob a suit can wear gets its own keyword. Each piece gets a child template per paintjob, tagged with that keyword. The furniture's set list is replaced by a list that picks one copy of the set, and each copy carries one paintjob's keyword. A power armor piece takes faction and epic paintjobs only through its suit.

### Examples

Cases from the load order, with the result matching must give. Each is a test.

- Laser Musket: its Creation Club Enclave paintjob, its "no paint" and Art of War's 22 paintjobs for every weapon, as their authors made them, plus America Rising 2's Enclave laser paintjob and 8 of Art of War's paintjobs by material.
- Pipe guns: two slots, Gunmetal's wood paintjobs and its metal paintjobs, each with a "no paint".
- Lever-action rifle: the six finishes of Wood Finishes for the Lever Action Rifle, as their author made them. Mahogany changes nothing, so it is the slot's "no paint".
- Police glasses: Clothing Color Variety paints the rims on the primary slot in one family and on the tertiary slot in another. The glasses keep one of the two slots, and the patch makes its "no paint".
- Combat Rifle: Gunmetal's 10mm paintjobs do not reach it. They share only scope, muzzle or magazine materials with it.
- Hunting Rifle: Art of War's Well-Oiled Machine and Tango-Foxtrot Bravo designs make the same swap on it, though they differ on other weapons. The rifle offers one.
- Hunting Rifle: Gunmetal's Combat Gun OG paintjob goes, as another paintjob makes the same replacements on it, and more.
- Marine armor left arm: the Marine pack's 20 armor and 20 underarmor paintjobs give it 20 paintjobs.
- Gamma Laser: its records name none of its materials, so it keeps all 24 paintjobs that fit it by author.
- T-60 torso: DC Guard Overhaul's paintjobs made for each piece give the torso each one once.

### Assumptions

Seen in game with the old script

- A child template keeps its parent's includes.
- A child template's include on a slot takes the place of its parent's.
- A set list's keyword reaches the pieces in it.
- A spawned item holds the paintjob the game picked, not the mod collection.

Read from vanilla's records

- An item takes the filter keywords of every list it spawns through. One keyword picks its base template, another a child of that template.
