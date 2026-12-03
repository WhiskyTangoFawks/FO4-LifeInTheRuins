# References

## M8r's Complex Item Sorter

Replaced. The sorter keeps what its classification, its tags for unique items and its naming order gave the player, not how they worked. Its UI and its rule language are rejected: rules on xEdit's field paths, first match across hundreds of files, made it hard to see why an item got its tag. Its unique items took their tag from their name override, so it did not follow their mods. Its naming order reset each naming rule group to vanilla and checked the group's shape, so a group another mod changed kept vanilla's order: in LitR, guns.

## Complex Sorter rule packs

FIS's rules, Extra Icons for FIS, 4estGimp's M8r Complex Item Sorter Enhancements, and Praxinator's fixes for LitR. Mined once for the exceptions LitR's mods need, not read on each run.

## RobCo Dynamic Item Sorter

Rejected. It tags items at runtime from JSON rules, so nothing shows what it tagged ([specification](specification.md), modlist author story 3).

## FIS, The NEW FallUI Item Sorter

Built on: it shows the tags. Its tags give nearly every kind of item an icon, often one for each weapon's look. Its weapon tag groups follow the weapon's look, and its uniques group mixes classes, so LitR's add-on replaces them ([design](design.md), Tag groups). LitR's add-on sets the tag groups outright, whatever FIS's grouping settings in its MCM say. Its AutoTags, which tag an untagged item by its name at runtime, are no part of the sorter: an item they tag is one the patch missed.
