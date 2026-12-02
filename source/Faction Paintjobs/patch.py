"""Makes Faction Paintjobs.esp from the load order without it: each item's paintjobs, through one keyword per group of paintjobs that go to the same items."""
import logging
import zlib
from collections.abc import Mapping
from copy import deepcopy
from dataclasses import dataclass

import medit
from medit import JsonRecord

from table import Table, table
from world import (
    ATTACH_PARENT_SLOTS,
    CONFIG,
    KEYWORDS,
    KYWD,
    PLUGIN,
    TARGET_KEYWORDS,
    Config,
    World,
    read,
)

MOD = 'Faction Paintjobs'
KEYWORD_PREFIX = 'FPJ_'
EDITOR_ID = 'EditorID'
LOOSE_MOD = 'LooseMod'
CONDITIONS = 'Conditions'
FIRST_FORM_ID = 0x800
LAST_FORM_ID = 0xFFFFFF

# A condition no recipe meets: GetRandomPercent gives 0 to 99. Mutagen writes a comparison value of 0 by leaving it out.
NEVER: JsonRecord = {
    'MutagenObjectType': 'ConditionFloat', 'CompareOperator': 'LessThan',
    'Data': {'MutagenObjectType': 'FunctionConditionData', 'Function': 'GetRandomPercent'}}

log = logging.getLogger('faction_paintjobs')


@dataclass(frozen=True)
class Group:
    """Paintjobs that go to exactly the same items, and the keyword they share."""
    keyword: str
    editor_id: str
    paintjobs: tuple[str, ...]
    items: frozenset[str]


def groups(world: World, chosen: Table) -> list[Group]:
    reach: dict[str, set[str]] = {}
    for item, paintjobs in chosen.items():
        for paintjob in paintjobs:
            reach.setdefault(paintjob, set()).add(item)
    by_items: dict[frozenset[str], list[str]] = {}
    for paintjob in sorted(reach, key=lambda key: world.paintjobs[key].order):
        by_items.setdefault(frozenset(reach[paintjob]), []).append(paintjob)
    by_keyword: dict[str, Group] = {}
    for items, paintjobs in by_items.items():
        first = world.paintjobs[paintjobs[0]]
        editor_id = f'{KEYWORD_PREFIX}{first.editor_id}_{first.form_key.partition(":")[0]}'
        group = Group(_form_key(editor_id), editor_id, tuple(paintjobs), items)
        if group.keyword in by_keyword:
            raise ValueError(f'{editor_id} and {by_keyword[group.keyword].editor_id} share the FormKey {group.keyword}.')
        by_keyword[group.keyword] = group
    return list(by_keyword.values())


def records(world: World, chosen: Table) -> list[JsonRecord | medit.NewRecord]:
    made = groups(world, chosen)
    keyword_of = {paintjob: group.keyword for group in made for paintjob in group.paintjobs}
    written: list[JsonRecord | medit.NewRecord] = [
        medit.NewRecord(KYWD, {'FormKey': group.keyword, EDITOR_ID: group.editor_id, 'Color': '#00FFFFFF', 'Type': 'ModAssociation'})
        for group in made]
    for form_key, keyword in keyword_of.items():
        omod = deepcopy(world.records[form_key].body)
        omod[TARGET_KEYWORDS] = [keyword]
        omod.pop(LOOSE_MOD, None)
        written.append(omod)
    for form_key in world.paintjobs.keys() - keyword_of.keys():
        for recipe in world.recipes[form_key]:
            written.append({**deepcopy(world.records[recipe].body), CONDITIONS: [deepcopy(NEVER)]})
    for item, paintjobs in chosen.items():
        keywords = {keyword_of[key] for key in paintjobs}
        slots = {world.paintjobs[key].slot for key in paintjobs}
        written.append(_adding(world.records[item].body, keywords, slots))
    return written


def _adding(item: JsonRecord, keywords: set[str], slots: set[str]) -> JsonRecord:
    """A copy of the item with the keywords and slots it lacks."""
    body = deepcopy(item)
    for field, added in ((KEYWORDS, keywords), (ATTACH_PARENT_SLOTS, slots)):
        held = body.get(field, [])
        body[field] = held + sorted(added - set(held))
    return body


def _form_key(editor_id: str) -> str:
    return f'{FIRST_FORM_ID + zlib.crc32(editor_id.encode()) % (LAST_FORM_ID - FIRST_FORM_ID):06X}:{PLUGIN}'


def _summary(world: World, chosen: Table) -> Mapping[str, int]:
    given = {paintjob for paintjobs in chosen.values() for paintjob in paintjobs}
    return {'items': len(chosen), 'paintjobs given': len(given), 'paintjobs no item gets': len(world.paintjobs) - len(given)}


def main() -> None:
    logging.basicConfig(level=logging.INFO, format='%(message)s')
    world = read(Config.load(CONFIG))
    chosen = table(world)
    plugin = medit.make_patch_plugin(PLUGIN, MOD, records(world, chosen), flags=[], replace=True)
    for diagnostic in plugin.diagnostics:
        log.warning('%s: %s', diagnostic.form_key, diagnostic.message)
    log.info('%s: %s.', PLUGIN, ', '.join(f'{count} {name}' for name, count in _summary(world, chosen).items()))


if __name__ == '__main__':
    main()
