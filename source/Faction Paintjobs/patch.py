"""Makes Faction Paintjobs.esp from the load order without it: each item's paintjobs, through one keyword per group of paintjobs that go to the same items."""
import logging
import zlib
from collections import Counter
from collections.abc import Mapping
from copy import deepcopy
from dataclasses import dataclass

import medit
from medit import JsonRecord

from table import Table, table
from world import (
    ATTACH_PARENT_SLOTS,
    ATTACH_POINT,
    COBJ,
    CONFIG,
    CREATED_OBJECT,
    KEYWORDS,
    KYWD,
    OBJECT_TYPE,
    OMOD,
    PLUGIN,
    TARGET_KEYWORDS,
    Config,
    Paintjob,
    World,
    read,
)

MOD = 'Faction Paintjobs'
EDITOR_ID_PREFIX = 'FPJ_'
FORM_KEY = 'FormKey'
EDITOR_ID = 'EditorID'
NO_PAINT_NAME: JsonRecord = {'TargetLanguage': 'English', 'Value': 'No Paint'}
LOOSE_MOD = 'LooseMod'
CONDITIONS = 'Conditions'
FIRST_FORM_ID = 0x800
LAST_FORM_ID = 0xFFFFFF

# A condition no recipe meets: GetRandomPercent gives 0 to 99. Mutagen writes a comparison value of 0 by leaving it out.
NEVER: JsonRecord = {
    OBJECT_TYPE: 'ConditionFloat', 'CompareOperator': 'LessThan',
    'Data': {OBJECT_TYPE: 'FunctionConditionData', 'Function': 'GetRandomPercent'}}

log = logging.getLogger('faction_paintjobs')


@dataclass(frozen=True)
class Group:
    """Paintjobs that go to exactly the same items, and the keyword they share."""
    keyword: str
    editor_id: str
    paintjobs: tuple[str, ...]
    items: frozenset[str]


def groups(paintjobs: Mapping[str, Paintjob], chosen: Table) -> list[Group]:
    reach: dict[str, set[str]] = {}
    for item, given in chosen.items():
        for paintjob in given:
            reach.setdefault(paintjob, set()).add(item)
    by_items: dict[frozenset[str], list[str]] = {}
    for paintjob in sorted(reach, key=lambda key: paintjobs[key].order):
        by_items.setdefault(frozenset(reach[paintjob]), []).append(paintjob)
    made: list[Group] = []
    for items, keys in by_items.items():
        first = paintjobs[keys[0]]
        editor_id = f'{EDITOR_ID_PREFIX}{first.editor_id}_{first.form_key.partition(":")[0]}'
        made.append(Group(_form_key(editor_id), editor_id, tuple(keys), items))
    return made


def records(world: World, chosen: Table) -> list[JsonRecord | medit.NewRecord]:
    no_paints = _made_no_paints(world)
    paintjobs = {**world.paintjobs, **{no_paint.form_key: no_paint for no_paint in no_paints.values()}}
    offered = {
        item: given | {no_paints[slot].form_key for key in given if (slot := world.paintjobs[key].slot) in no_paints}
        for item, given in chosen.items()}
    made = groups(paintjobs, offered)
    keyword_of = {paintjob: group.keyword for group in made for paintjob in group.paintjobs}
    written: list[JsonRecord | medit.NewRecord] = [
        medit.NewRecord(KYWD, {FORM_KEY: group.keyword, EDITOR_ID: group.editor_id, 'Color': '#00FFFFFF', 'Type': 'ModAssociation'})
        for group in made]
    for form_key, keyword in keyword_of.items():
        if form_key in world.paintjobs:
            omod = deepcopy(world.records[form_key].body)
            omod[TARGET_KEYWORDS] = [keyword]
            omod.pop(LOOSE_MOD, None)
            written.append(omod)
        else:
            written += _no_paint(world, paintjobs[form_key], keyword)
    for form_key in world.paintjobs.keys() - keyword_of.keys():
        for recipe in world.recipes[form_key]:
            written.append({**deepcopy(world.records[recipe].body), CONDITIONS: [deepcopy(NEVER)]})
    for item, given in offered.items():
        keywords = {keyword_of[key] for key in given}
        slots = {paintjobs[key].slot for key in given}
        written.append(_adding(world.records[item].body, keywords, slots))
    new_keys = Counter(record.document[FORM_KEY] for record in written if isinstance(record, medit.NewRecord))
    if clashing := sorted(key for key, count in new_keys.items() if count > 1):
        raise ValueError(f'The patch makes more than one record with each of the FormKeys {clashing}.')
    return written


def _made_no_paints(world: World) -> dict[str, Paintjob]:
    """By slot, the "no paint" the patch makes for each slot that paintjobs use and the load order has no "no paint" for."""
    slots = {paintjob.slot for paintjob in world.paintjobs.values()} - {
        paintjob.slot for paintjob in world.paintjobs.values() if paintjob.is_no_paint}
    after_all = max((paintjob.load_rank for paintjob in world.paintjobs.values()), default=0) + 1
    made: dict[str, Paintjob] = {}
    for slot in slots:
        editor_id = f'{EDITOR_ID_PREFIX}NoPaint_{world.records[slot].editor_id}_{slot.partition(":")[0]}'
        made[slot] = Paintjob(_form_key(editor_id), editor_id, slot, frozenset(), frozenset(), frozenset(), frozenset(), after_all)
    return made


def _no_paint(world: World, no_paint: Paintjob, keyword: str) -> list[medit.NewRecord]:
    """The made "no paint" and its recipe. It is the same kind of OMOD as the earliest paintjob on its slot."""
    earliest = min((paintjob for paintjob in world.paintjobs.values() if paintjob.slot == no_paint.slot), key=lambda paintjob: paintjob.order)
    recipe_id = f'co_{no_paint.editor_id}'
    return [
        medit.NewRecord(OMOD, {
            OBJECT_TYPE: world.records[earliest.form_key].body[OBJECT_TYPE], FORM_KEY: no_paint.form_key, EDITOR_ID: no_paint.editor_id,
            'Name': NO_PAINT_NAME, ATTACH_POINT: no_paint.slot, TARGET_KEYWORDS: [keyword]}),
        medit.NewRecord(COBJ, {
            FORM_KEY: _form_key(recipe_id), EDITOR_ID: recipe_id, CREATED_OBJECT: no_paint.form_key, 'CreatedObjectCounts': [{'Count': 1}]})]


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
