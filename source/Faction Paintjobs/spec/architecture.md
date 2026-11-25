# Architecture

## Modules

| Module | Owns | Masters | Required |
|---|---|---|---|
| The patcher, with its configuration | The patch: built from the load order and the configuration. | None | Yes |
| `Faction Paintjobs.esp`, the patch | The distribution, the material fit, the paintjob each item keeps, and paintjob recipes. | Each plugin whose records it overrides or names | Yes |
| The cleanup script | Each replacer: the same rules, run by the replacer's build on its author's plugin. | None | For each replaced mod |

## Dependencies

- The paintjob mods, each through its replacer (modlist author story 5). A replacer's build reads its author's plugin, so the author's mod stays installed.

## Rules

- The patch loads after every mod whose paintjobs, items or leveled lists it reads.
- A replacer, not the patch, removes what a paintjob mod ships beyond its own paintjobs: a patch cannot remove a record, and an override left in place reverts the mods it beats.
- A build replaces the patch, so a change goes into the patcher or its configuration, never into the patch.
