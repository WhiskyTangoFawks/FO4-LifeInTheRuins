# Architecture

## Modules

| Module | Owns | Reads |
|---|---|---|
| The patch | Each item's tag: in its name, and in the naming rule groups. The body part keywords that armor naming needs. The order of each naming rule group: the base name first, and each descriptor on the subtitle line. | The load order and the classification |
| The classification | LitR's classification and exceptions, as data. | |
| The tag configuration | A FIS tag configuration add-on: each tag's icon and colour. | |
| The tag groups | A FIS categories add-on: the tag groups, which collapse tags by class in the Pip-Boy and containers. | |

## Dependencies

- FIS, The NEW FallUI Item Sorter: maps each tag to an icon and a colour, and groups tags, from its own files and its add-ons.
- FallUI - Icon Library: the icons.
- FallUI: shows a tag as an icon, and the text after a pipe as the subtitle.

## Rules

The tagging and the naming order are separate parts of the patch's build. The naming order reads the tags the tagging gives.
