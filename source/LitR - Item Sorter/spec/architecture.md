# Architecture

## Shipped files

| File | Owns | Required |
|---|---|---|
| The patch | Each item's tag: in its name, in the naming rule groups, and in a unique item's name override. The keywords that armor naming and exceptions need. The order of each naming rule group. | Yes |
| The tag configuration | A FIS tag configuration add-on: each tag's icon and colour. | With FIS |
| The tag groups | A FIS categories add-on: the tag groups. | With FIS |

The build writes the whole patch from the load order, so it has no plugin source. Its masters are the plugins it overrides. It loads in the LitR - Patches separator, as it edits no cells.

## Code modules

| Module | Gives | Owns |
|---|---|---|
| `world.py` | The world: the items, as the facts their tags come from, and the naming rule groups | All reads of the load order, and the merges scripts make, as data |
| `tagging.py` | Each item's tag. For the items the game names at runtime, the keyword rules, and the keywords the patch adds for body parts and exceptions | The tag set, the classification and its exceptions, as data |
| `naming.py` | Each naming rule group with its tag rules and in naming order, or the reason it cannot be ordered | The naming order, and the base names the records cannot show, as data |
| `patch.py` | The patch and the report of each run | |
| `fis.py` | The tag configuration and the tag groups | Each tag's tag group, icon and colour |

## Rules between modules

- Only `world.py` reads the load order. It fetches records, then resolves them to the world in a pure step, which its tests feed with captured records. The other modules are pure, and their tests build a world directly.
- `tagging.py` gives every item's tag through one interface. For an item the game names at runtime, it evaluates the keyword rules as the game does ([design](design.md), Weapons and armor).
- `naming.py` reads only the naming rule groups, the tagging's keyword rules, and its base names.
- `patch.py` reads the world, the tagging and the naming, and nothing else.
- Nothing imports `fis.py`. It reads only the tag set. The build runs it as a step of its own, so removing FIS removes `fis.py` and its step.

## Dependencies

- FIS, The NEW FallUI Item Sorter: maps each tag to an icon and a colour, and groups tags, from its own files and its add-ons.
- FallUI - Icon Library: the icons.
- FallUI: shows a tag as an icon, and the text after a pipe as the subtitle.
