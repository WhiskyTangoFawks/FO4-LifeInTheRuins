# Design

## Layers

Three layers decide what the player sees, and each changes without the others.

- The tag: what the item is. The patch holds it.
- The icon: how a tag looks. The tag configuration holds it.
- The tag group: which tags collapse together, and their order. The tag groups add-on holds it.

A tag decides its item's tag group on its own, as FIS groups by the tag alone ([principles](principles.md), A tag group is information). So a tag is as fine as the finest tag group needs: a weapon's tag fixes its perk class, automatic included, and may name the weapon within that class.

## Tag groups

A weapon's tag group is the combat perk for how the player uses it. A weapon no combat perk boosts has a tag group of its own.

An apparel item's tag group is the slot the player fills with it: head, face, the clothing under armor, torso, arms, and legs, with left and right together. An item that covers several slots goes in the group of its outermost or largest part, and one that takes the body slot is clothing. Items that fill no clothing or armor slot share a tag group. Power armor has its own, as its pieces go on a frame. So does apparel the player cannot wear, such as kids' clothes and dog armor, as the player only gives it away.

Aid, misc, junk, mods and ammo take FIS's stock tag groups, and misc gains one for quest items, apart from loot ([specification](specification.md), player story 6). Items that only open a menu have a tag group of their own, as the player never uses them as items.

## Classification

An item's tag comes from what its data says it is: its record type, then its keywords, flags, attach points and preview transform, and the quests and recipes that use it. An exception wins over the data. A misc or junk item is valuable by its value for its weight alone. A quest item is one a quest marks as a quest object. A holotape that a recipe crafts only opens a menu, as no quest or place hands it out. A record whose name a mod's script shows as text gets no tag.

## Weapons and armor

A weapon's or armor's name is built in game from its mods by the naming rule groups, so its tag is a rule in its group, chosen from the item's keywords. Those are the keywords the game's perks test, such as pistol, rifle, automatic and heavy, so the tag and the perks that apply always agree ([specification](specification.md), player story 8). A unique item's name override replaces that name, so its tag goes into the override, from the item as it spawns. An exception for such an item has the patch add a keyword, and a tag rule that matches it.

## Naming order

In each naming rule group, the base name comes first, after the tag. Each descriptor follows after a pipe, so FallUI shows it on the subtitle line.

A group the game merges into others at runtime takes their order. Groups that share such a group are ordered together, or the run names them.
