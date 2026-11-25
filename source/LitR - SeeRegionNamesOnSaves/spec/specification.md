# LitR - SeeRegionNamesOnSaves

A patch generated from the load order that keeps Region Names on Save Files working in LitR. That mod names each save by the region the player is in, through regions it adds to exterior cells, and every mod that overrides one of those cells after it drops them. The patch adds them back to each cell's winning copy.

As a player, I want:

1. A save made in an exterior cell to name its region, whichever mods change the cell.
2. Every other change a mod makes to the cell to hold, as without the patch.

As a modlist author, I want:

1. The patch made by its build from the load order, so it follows a mod update with no edit by hand.
2. The patch to override only the cells that lack a region, so it adds no conflict elsewhere.
3. When finding the cell that provides a region, partial form overrides are skipped and earlier mods are checked, since the game ignores a partial form's fields.
