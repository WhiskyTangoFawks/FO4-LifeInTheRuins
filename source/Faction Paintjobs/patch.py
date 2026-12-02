"""Makes Faction Paintjobs.esp from the load order without it: each item's paintjobs, through one keyword per group of paintjobs that go to the same items, and its default paintjobs, through mod collections in its base templates."""
import logging
import zlib
from collections import Counter
from collections.abc import Mapping
from copy import deepcopy
from dataclasses import dataclass

import medit
from medit import JsonRecord

from claims import default_tier
from table import Table, table, with_no_paints
from world import (
    ATTACH_PARENT_SLOTS,
    ATTACH_POINT,
    COBJ,
    CONFIG,
    CREATED_OBJECT,
    DEFAULT,
    EDITOR_ID_PREFIX,
    INCLUDED_MOD,
    INCLUDES,
    KEYWORDS,
    KYWD,
    MOD_COLLECTION,
    NAME,
    OBJECT_TEMPLATES,
    OBJECT_TYPE,
    OMOD,
    PLUGIN,
    RECORD_FLAGS,
    TARGET_KEYWORDS,
    VALUE,
    Config,
    Paintjob,
    World,
    patch_form_key,
    read,
)

MOD = 'Faction Paintjobs'
FORM_KEY = 'FormKey'
EDITOR_ID = 'EditorID'
LOOSE_MOD = 'LooseMod'
COLLECTION_TYPE = 'ObjectModification'
# Mutagen names one flag two ways: on a mod collection's includes and on a template's.
COLLECTION_PICKS_ONE = 'DoNotUseAll'
TEMPLATE_PICKS_ONE = 'DontUseAll'
# Mutagen names a template's parent template index AddonIndex, and leaves it out of a base template.
PARENT_TEMPLATE = 'AddonIndex'
# make_patch_plugin takes a new record as a read gives it, which shows the mod collection flag three ways.
COLLECTION_FLAGS: JsonRecord = {
    RECORD_FLAGS: MOD_COLLECTION, 'Fallout4MajorRecordFlags': [hex(MOD_COLLECTION)], 'MajorFlags': [hex(MOD_COLLECTION)]}
CONDITIONS = 'Conditions'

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
        made.append(Group(patch_form_key(editor_id), editor_id, tuple(keys), items))
    return made


def records(world: World, chosen: Table, defaults: frozenset[str]) -> list[JsonRecord | medit.NewRecord]:
    """The patch's records, from a world with its "no paints" made, its table, and the paintjobs the default tier claims."""
    made = groups(world.paintjobs, chosen)
    keyword_of = {paintjob: group.keyword for group in made for paintjob in group.paintjobs}
    written: list[JsonRecord | medit.NewRecord] = [
        medit.NewRecord(KYWD, {FORM_KEY: group.keyword, EDITOR_ID: group.editor_id, 'Color': '#00FFFFFF', 'Type': 'ModAssociation'})
        for group in made]
    for form_key, keyword in keyword_of.items():
        if form_key in world.records:
            omod = deepcopy(world.records[form_key].body)
            omod[TARGET_KEYWORDS] = [keyword]
            omod.pop(LOOSE_MOD, None)
            written.append(omod)
        else:
            written += _no_paint(world, world.paintjobs[form_key], keyword)
    for form_key in world.paintjobs.keys() - keyword_of.keys():
        for recipe in world.recipes[form_key]:
            written.append({**deepcopy(world.records[recipe].body), CONDITIONS: [deepcopy(NEVER)]})
    held_collections: dict[tuple[str, ...], medit.NewRecord] = {}
    for item, given in chosen.items():
        item_defaults = given & defaults
        by_slot = _default_by_slot(world.paintjobs, item_defaults)
        collections = {slot: _collection(world, slot, keys) for slot, keys in by_slot.items()}
        body = _adding(world.records[item].body, {keyword_of[key] for key in given}, {world.paintjobs[key].slot for key in given})
        for slot in _distribute(world, body, {slot: collection.document[FORM_KEY] for slot, collection in collections.items()}, item_defaults):
            held_collections[by_slot[slot]] = collections[slot]
        written.append(body)
    written += held_collections.values()
    new_keys = Counter(record.document[FORM_KEY] for record in written if isinstance(record, medit.NewRecord))
    if clashing := sorted(key for key, count in new_keys.items() if count > 1):
        raise ValueError(f'The patch makes more than one record with each of the FormKeys {clashing}.')
    return written


def _no_paint(world: World, no_paint: Paintjob, keyword: str) -> list[medit.NewRecord]:
    """The made "no paint" and its recipe. It is the same kind of OMOD as the earliest paintjob on its slot."""
    earliest = min(
        (paintjob for paintjob in world.paintjobs.values() if paintjob.slot == no_paint.slot and paintjob.form_key in world.records),
        key=lambda paintjob: paintjob.order)
    recipe_id = f'co_{no_paint.editor_id}'
    return [
        medit.NewRecord(OMOD, {
            OBJECT_TYPE: world.records[earliest.form_key].body[OBJECT_TYPE], FORM_KEY: no_paint.form_key, EDITOR_ID: no_paint.editor_id,
            NAME: {'TargetLanguage': 'English', VALUE: no_paint.name}, ATTACH_POINT: no_paint.slot, TARGET_KEYWORDS: [keyword]}),
        medit.NewRecord(COBJ, {
            FORM_KEY: patch_form_key(recipe_id), EDITOR_ID: recipe_id, CREATED_OBJECT: no_paint.form_key,
            'CreatedObjectCounts': [{'Count': 1}]})]


def _default_by_slot(paintjobs: Mapping[str, Paintjob], defaults: frozenset[str]) -> dict[str, tuple[str, ...]]:
    """By slot, an item's default paintjobs, earliest first, on each slot where one of them changes how it looks."""
    by_slot: dict[str, list[str]] = {}
    for key in sorted(defaults, key=lambda key: paintjobs[key].order):
        by_slot.setdefault(paintjobs[key].slot, []).append(key)
    return {slot: tuple(keys) for slot, keys in by_slot.items() if not all(paintjobs[key].is_no_paint for key in keys)}


def _collection(world: World, slot: str, keys: tuple[str, ...]) -> medit.NewRecord:
    editor_id = f'{EDITOR_ID_PREFIX}Default_{world.records[slot].editor_id}_{zlib.crc32("|".join(keys).encode()):08X}'
    return medit.NewRecord(OMOD, {
        OBJECT_TYPE: COLLECTION_TYPE, FORM_KEY: patch_form_key(editor_id), EDITOR_ID: editor_id, **COLLECTION_FLAGS, ATTACH_POINT: slot,
        INCLUDES: [{INCLUDED_MOD: key, COLLECTION_PICKS_ONE: True} for key in keys]})


def _distribute(world: World, item: JsonRecord, collections: Mapping[str, str], defaults: frozenset[str]) -> set[str]:
    """Puts each collection in each of the item's base templates, in place of an OMOD on its slot that it holds. Another OMOD there
    stays. An item with no template gets an empty default one first. Gives the slots whose collections a template holds."""
    templates: list[JsonRecord] = item.setdefault(OBJECT_TEMPLATES, [])
    if not templates:
        templates.append({DEFAULT: True})
    placed: set[str] = set()
    for template in templates:
        if PARENT_TEMPLATE in template:
            continue
        for slot, collection in collections.items():
            includes: list[JsonRecord] = template.get(INCLUDES, [])
            on_slot = next((include for include in includes if world.slot_of(include.get(INCLUDED_MOD)) == slot), None)
            if on_slot is None:
                template[INCLUDES] = [*includes, {INCLUDED_MOD: collection, TEMPLATE_PICKS_ONE: True}]
            elif on_slot[INCLUDED_MOD] in defaults:
                on_slot[INCLUDED_MOD] = collection
            else:
                continue
            placed.add(slot)
    return placed


def _adding(item: JsonRecord, keywords: set[str], slots: set[str]) -> JsonRecord:
    """A copy of the item with the keywords and slots it lacks."""
    body = deepcopy(item)
    for field, added in ((KEYWORDS, keywords), (ATTACH_PARENT_SLOTS, slots)):
        held = body.get(field, [])
        body[field] = held + sorted(added - set(held))
    return body


def _summary(world: World, chosen: Table) -> Mapping[str, int]:
    given = {paintjob for paintjobs in chosen.values() for paintjob in paintjobs}
    return {'items': len(chosen), 'paintjobs given': len(given), 'paintjobs no item gets': len(world.paintjobs) - len(given)}


def main() -> None:
    logging.basicConfig(level=logging.INFO, format='%(message)s')
    config = Config.load(CONFIG)
    world = with_no_paints(read(config))
    chosen = table(world)
    plugin = medit.make_patch_plugin(PLUGIN, MOD, records(world, chosen, default_tier(world.paintjobs, config.default_words)), flags=[], replace=True)
    for diagnostic in plugin.diagnostics:
        log.warning('%s: %s', diagnostic.form_key, diagnostic.message)
    log.info('%s: %s.', PLUGIN, ', '.join(f'{count} {name}' for name, count in _summary(world, chosen).items()))


if __name__ == '__main__':
    main()
