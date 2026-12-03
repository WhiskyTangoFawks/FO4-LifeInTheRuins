"""Makes Faction Paintjobs.esp from the load order without it: each item's paintjobs, through one keyword per group of paintjobs that go to
the same items, and the paintjobs it spawns with, through mod collections in its object templates."""
import logging
import zlib
from collections import Counter
from collections.abc import Mapping, Sequence
from copy import deepcopy
from dataclasses import dataclass
from typing import NamedTuple

import medit
from medit import JsonRecord

from claims import DEFAULT_TIER, Claim, Claims, claim, look_slots, suit_children
from table import Table, table, with_no_paints
from world import (
    ATTACH_PARENT_SLOTS,
    ATTACH_POINT,
    COBJ,
    CONFIG,
    CREATED_OBJECT,
    DEFAULT,
    DEFAULT_OUTFIT,
    EDITOR_ID_PREFIX,
    ENTRIES,
    ENTRY,
    FILTER_KEYWORD,
    FILTER_KEYWORDS,
    FLAGS,
    INCLUDED_MOD,
    INCLUDES,
    INVENTORY_TEMPLATE,
    ITEM,
    ITEMS,
    KEYWORDS,
    KYWD,
    LVLI,
    LVLN,
    MOD_COLLECTION,
    NAME,
    OBJECT_TEMPLATES,
    OBJECT_TYPE,
    OMOD,
    OTFT,
    PARENT_TEMPLATE,
    PLUGIN,
    POWER_ARMOR_STAND,
    RECORD_FLAGS,
    REFERENCE,
    TARGET_KEYWORDS,
    TRAIT_TEMPLATES,
    VALUE,
    Config,
    Faction,
    Paintjob,
    Record,
    World,
    patch_form_key,
    read,
    trait_template,
)

MOD = 'Faction Paintjobs'
FORM_KEY = 'FormKey'
EDITOR_ID = 'EditorID'
LOOSE_MOD = 'LooseMod'
COLLECTION_TYPE = 'ObjectModification'
# Mutagen names one flag two ways: on a mod collection's includes and on a template's.
COLLECTION_PICKS_ONE = 'DoNotUseAll'
TEMPLATE_PICKS_ONE = 'DontUseAll'
# make_patch_plugin takes a new record as a read gives it, which shows a record flag three ways.
COLLECTION_FLAGS: JsonRecord = {
    RECORD_FLAGS: MOD_COLLECTION, 'Fallout4MajorRecordFlags': [hex(MOD_COLLECTION)], 'MajorFlags': [hex(MOD_COLLECTION)]}
# Vanilla's restricted template keywords, such as if_Epic_Restricted, carry this flag. Its plain ones, such as if_tmp_Pistol, do not.
RESTRICTED = 0x8000
RESTRICTED_FLAGS: JsonRecord = {RECORD_FLAGS: RESTRICTED, 'Fallout4MajorRecordFlags': ['VisibleWhenDistant'], 'MajorFlags': [hex(RESTRICTED)]}
CHANCE = 'Chance'
# The chance vanilla gives a leveled list's only filter keyword.
ALWAYS = 2.3283064370807974e-08
LEVEL, COUNT = 'Level', 'Count'
# A leveled list with this flag picks one of its entries at or below the player's level.
PICKS_ANY_LEVEL = 'CalculateFromAllLevelsLessThanOrEqualPlayer'
USE_ALL = 'UseAll'
# The record index reads a furniture's UsesSkill past a WBDT that holds only its bench type, which make_patch_plugin then refuses
# (Modbench #2427, Mutagen's overlay). The bytes hold no skill.
USES_SKILL, WBDT_STATE, BENCH_TYPE_ONLY = 'UsesSkill', 'WBDTDataTypeState', 'Break0'

# A mod collection by its tier, slot and paintjobs.
CollectionKey = tuple[str, str, tuple[str, ...]]
CONDITIONS = 'Conditions'

# A condition no recipe meets: GetRandomPercent gives 0 to 99. Mutagen writes a comparison value of 0 by leaving it out.
NEVER: JsonRecord = {
    OBJECT_TYPE: 'ConditionFloat', 'CompareOperator': 'LessThan',
    'Data': {OBJECT_TYPE: 'FunctionConditionData', 'Function': 'GetRandomPercent'}}

log = logging.getLogger('faction_paintjobs')


class Tagged(NamedTuple):
    """A faction's or the epic tier's paintjobs on an item, and the keyword whose templates take them."""
    tier: str
    keyword: str
    paintjobs: frozenset[str]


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


def records(world: World, chosen: Table, claims: Claims) -> list[JsonRecord | medit.NewRecord]:
    """The patch's records, from a world with its "no paints" made, its table, and the tiers' and factions' claims."""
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
    keyed: list[tuple[Claim, str]] = []
    suit_copies: dict[tuple[str, str], medit.NewRecord] = {}
    for each in claims.tagged:
        keyword = _tier_keyword(world, each.faction)
        if keyword not in world.records:
            written.append(_restricted_keyword(keyword, _made_keyword_id(each.faction)))
        suited, made_suits = _suited(world, each, suit_copies)
        written += _tagging(world, each.lists - each.rewired, keyword) + _rewired(world, each, keyword, suited) + made_suits
        keyed.append((each, keyword))
    written += suit_copies.values()
    worn = _suit_templates(world, chosen, claims)
    written += [_restricted_keyword(_suit_keyword(world, paintjob), _suit_keyword_id(world, paintjob)) for paintjob in sorted({
        paintjob for _, paintjob in suit_copies})]
    held: dict[CollectionKey, medit.NewRecord] = {}
    for item, given in chosen.items():
        body = _adding(world.records[item].body, {keyword_of[key] for key in given}, {world.paintjobs[key].slot for key in given})
        held |= _distribute(world, body, given & claims.default, [
            Tagged(each.faction.name, keyword, given & each.paintjobs) for each, keyword in keyed if item in each.items])
        body[OBJECT_TEMPLATES] += [
            {PARENT_TEMPLATE: index, KEYWORDS: [_suit_keyword(world, paintjob)], INCLUDES: [{INCLUDED_MOD: paintjob, TEMPLATE_PICKS_ONE: True}]}
            for index, added in sorted(worn.get(item, {}).items())
            for paintjob in sorted(added, key=lambda key: world.paintjobs[key].order)]
        written.append(body)
    written += held.values()
    keys = Counter(record.document[FORM_KEY] if isinstance(record, medit.NewRecord) else record.get(FORM_KEY) for record in written)
    if clashing := sorted(key for key, count in keys.items() if key and count > 1):
        raise ValueError(f'The patch writes more than one record with each of the FormKeys {clashing}.')
    return written


def _tier_keyword(world: World, faction: Faction) -> str:
    """The keyword the configuration names, from the load order, else the one the patch makes."""
    if faction.keyword is None:
        return patch_form_key(_made_keyword_id(faction))
    found = [record for record in world.records.values() if record.record_type == KYWD and record.editor_id == faction.keyword]
    if not found:
        raise ValueError(f'{faction.name}: the load order has no keyword {faction.keyword}.')
    if not int(found[0].body.get(RECORD_FLAGS, 0)) & RESTRICTED:
        raise ValueError(f'{faction.name}: {faction.keyword} is no restricted keyword, so its templates would spawn on any gear.')
    return found[0].form_key


def _made_keyword_id(faction: Faction) -> str:
    return f'{EDITOR_ID_PREFIX}if_tmp_{faction.name}_Restricted'


def _restricted_keyword(form_key: str, editor_id: str) -> medit.NewRecord:
    return medit.NewRecord(KYWD, {
        FORM_KEY: form_key, EDITOR_ID: editor_id, **RESTRICTED_FLAGS, 'Color': '#00FFFFFF', 'Type': 'InstantiationFilter'})


def _suit_keyword_id(world: World, paintjob: str) -> str:
    return f'{EDITOR_ID_PREFIX}if_tmp_PA_{world.paintjobs[paintjob].editor_id}_{paintjob.partition(":")[0]}'


def _suit_keyword(world: World, paintjob: str) -> str:
    return patch_form_key(_suit_keyword_id(world, paintjob))


def _suited(
        world: World, claim: Claim, copies: dict[tuple[str, str], medit.NewRecord]) -> tuple[dict[str, str], list[medit.NewRecord]]:
    """For each furniture of the faction, the list its suit's lists give way to: the copy of its suit that wears the faction's one
    paintjob, else a list that picks one of the copies that wear each of them. Adds the copies to those made. Gives the lists that pick."""
    suited: dict[str, str] = {}
    pickers: list[medit.NewRecord] = []
    for stand, paintjobs in sorted(claim.suits.items()):
        wearing = [_suit_copy(world, stand, paintjob, copies) for paintjob in sorted(paintjobs, key=lambda key: world.paintjobs[key].order)]
        if len(wearing) == 1:
            suited[stand] = wearing[0]
            continue
        editor_id = f'{EDITOR_ID_PREFIX}{claim.faction.name}_{world.records[stand].editor_id}_Suits'
        suited[stand] = patch_form_key(editor_id)
        pickers.append(medit.NewRecord(LVLI, {
            FORM_KEY: suited[stand], EDITOR_ID: editor_id, FLAGS: [PICKS_ANY_LEVEL],
            ENTRIES: [{ENTRY: {LEVEL: 1, REFERENCE: copy, COUNT: 1}} for copy in wearing]}))
    return suited, pickers


def _suit_copy(world: World, stand: str, paintjob: str, copies: dict[tuple[str, str], medit.NewRecord]) -> str:
    """A list that spawns every list the furniture holds, carrying the paintjob's suit keyword, made once."""
    if (stand, paintjob) not in copies:
        editor_id = f'{EDITOR_ID_PREFIX}{world.records[stand].editor_id}_{world.paintjobs[paintjob].editor_id}_{paintjob.partition(":")[0]}'
        copies[stand, paintjob] = medit.NewRecord(LVLI, {
            FORM_KEY: patch_form_key(editor_id), EDITOR_ID: editor_id, FLAGS: [USE_ALL],
            ENTRIES: [{ENTRY: {LEVEL: 1, REFERENCE: key, COUNT: 1}} for key in sorted(world.gear[stand] & world.lists.keys())],
            FILTER_KEYWORDS: [{FILTER_KEYWORD: _suit_keyword(world, paintjob), CHANCE: ALWAYS}]})
    return copies[stand, paintjob].document[FORM_KEY]


def _suit_templates(world: World, chosen: Table, claims: Claims) -> dict[str, dict[int, set[str]]]:
    """For each power armor piece, by base template, the paintjobs a child of it takes, tagged with their suit keywords."""
    wearing: dict[str, set[str]] = {}
    for each in claims.tagged:
        for stand, paintjobs in each.suits.items():
            wearing.setdefault(stand, set()).update(paintjobs)
    worn: dict[str, dict[int, set[str]]] = {}
    for stand, paintjobs in wearing.items():
        for piece, by_base in suit_children(world, chosen, claims.default, stand, frozenset(paintjobs)).items():
            for index, added in by_base.items():
                worn.setdefault(piece, {}).setdefault(index, set()).update(added)
    return worn


def _tagging(world: World, lists: frozenset[str], keyword: str) -> list[JsonRecord]:
    """The leveled lists that lack the keyword, with it."""
    tagged: list[JsonRecord] = []
    for form_key in sorted(lists):
        body = deepcopy(world.records[form_key].body)
        held: list[JsonRecord] = body.get(FILTER_KEYWORDS, [])
        if (chances := _with_keyword(held, keyword)) != held:
            body[FILTER_KEYWORDS] = chances
            tagged.append(body)
    return tagged


def _with_keyword(chances: list[JsonRecord], keyword: str) -> list[JsonRecord]:
    """The filter keyword chances, with the keyword if they lack it."""
    return chances if keyword in {chance.get(FILTER_KEYWORD) for chance in chances} else [*chances, {FILTER_KEYWORD: keyword, CHANCE: ALWAYS}]


def _rewired(world: World, claim: Claim, keyword: str, suited: Mapping[str, str]) -> list[JsonRecord | medit.NewRecord]:
    """The faction's own lists and gear, pointing at its copy of each list and record it copies, and its furniture at the list its suit's
    lists give way to, and those copies. A copy of a list drops the other factions' keywords. A copy of a borrowed list, and each of its
    own lists, carries the faction's."""
    editor_ids = {key: f'{EDITOR_ID_PREFIX}{claim.faction.name}_{world.records[key].editor_id}' for key in claim.copied | claim.shared}
    version = {key: patch_form_key(editor_id) for key, editor_id in editor_ids.items()}
    written: list[JsonRecord | medit.NewRecord] = []
    for key in sorted(claim.rewired | claim.copied):
        record = world.records[key]
        named = world.gear[key] if key in world.gear else world.lists[key].held
        body = _repointed(record, {name: version[name] for name in named if name in version})
        if BENCH_TYPE_ONLY in body.get(WBDT_STATE, []):
            body.pop(USES_SKILL, None)
        if key in suited:
            body[ITEMS] = [entry for entry in body.get(ITEMS, []) if entry.get(ITEM, {}).get(ITEM) not in world.lists] + [
                {ITEM: {ITEM: suited[key], COUNT: 1}}]
        if record.record_type == LVLI:
            chances: list[JsonRecord] = body.get(FILTER_KEYWORDS, [])
            if key in version:
                chances = [
                    chance for chance in chances
                    if (found := world.records.get(chance.get(FILTER_KEYWORD))) is None or found.editor_id not in claim.rivals]
            if key in claim.borrowed | claim.lists:
                chances = _with_keyword(chances, keyword)
            if chances or FILTER_KEYWORDS in body:
                body[FILTER_KEYWORDS] = chances
        written.append(medit.NewRecord(record.record_type, {**body, FORM_KEY: version[key], EDITOR_ID: editor_ids[key]}) if key in version else body)
    return written


def _repointed(record: Record, to: Mapping[str, str]) -> JsonRecord:
    """The record, with its gear pointing at the records `to` gives in place of those it names: a leveled list's or leveled NPC's
    entries, an outfit's items, an NPC's items, outfit, power armor furniture and inventory template, and a furniture's items. Only its
    inventory changes template, as a copy has no face of its own."""
    body = deepcopy(record.body)
    if record.record_type in (LVLI, LVLN):
        for entry in body.get(ENTRIES, []):
            data = entry.get(ENTRY, {})
            data[REFERENCE] = to.get(data.get(REFERENCE), data.get(REFERENCE))
    elif record.record_type == OTFT:
        body[ITEMS] = [to.get(item, item) for item in body.get(ITEMS, [])]
    else:
        for entry in body.get(ITEMS, []):
            item = entry.get(ITEM, {})
            item[ITEM] = to.get(item.get(ITEM), item.get(ITEM))
        for field in (DEFAULT_OUTFIT, POWER_ARMOR_STAND):
            if field in body:
                body[field] = to.get(body[field], body[field])
        template = trait_template(body, INVENTORY_TEMPLATE)
        if template is not None and template in to:
            body.setdefault(TRAIT_TEMPLATES, {})[INVENTORY_TEMPLATE] = to[template]
    return body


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


def _distribute(
        world: World, item: JsonRecord, defaults: frozenset[str], tagged: Sequence[Tagged],
) -> dict[CollectionKey, medit.NewRecord]:
    """Puts the item's default paintjobs into its base templates. Puts each tagged tier's paintjobs into the item's templates that carry
    its keyword, else into a new child of each base template that carries it. A child gets none on a slot where its base template sets
    how the item looks. An item with no template gets an empty default one first. Gives the collections the templates hold."""
    templates: list[JsonRecord] = item.setdefault(OBJECT_TEMPLATES, [])
    if not templates:
        templates.append({DEFAULT: True})
    bases = [index for index, template in enumerate(templates) if PARENT_TEMPLATE not in template]
    looks = {index: look_slots(world, templates[index], defaults) for index in bases}
    made: dict[CollectionKey, medit.NewRecord] = {}
    _place(world, DEFAULT_TIER, [templates[index] for index in bases], defaults, made)
    for name, keyword, keys in tagged:
        if not keys:
            continue
        carrying = [template for template in templates if keyword in template.get(KEYWORDS, [])]
        if carrying:
            _place(world, name, carrying, keys, made)
            continue
        for index in bases:
            child: JsonRecord = {PARENT_TEMPLATE: index, KEYWORDS: [keyword]}
            _place(world, name, [child], frozenset(key for key in keys if world.paintjobs[key].slot not in looks[index]), made)
            if child.get(INCLUDES):
                templates.append(child)
    held = {include.get(INCLUDED_MOD) for template in templates for include in template.get(INCLUDES, [])}
    return {key: collection for key, collection in made.items() if collection.document[FORM_KEY] in held}


def _place(
        world: World, tier: str, templates: Sequence[JsonRecord], keys: frozenset[str], made: dict[CollectionKey, medit.NewRecord]) -> None:
    """Puts the tier's collection for each slot into each template, in place of an OMOD on its slot that it holds, or of a collection
    made before. Another OMOD there stays. Adds the collections to those made."""
    for slot, slot_keys in _by_slot(world.paintjobs, keys).items():
        collection = made.setdefault((tier, slot, slot_keys), _collection(world, tier, slot, slot_keys))
        slot_of = {record.document[FORM_KEY]: record.document[ATTACH_POINT] for record in made.values()}
        for template in templates:
            includes: list[JsonRecord] = template.get(INCLUDES, [])
            on_slot = next((
                include for include in includes
                if (world.slot_of(include.get(INCLUDED_MOD)) or slot_of.get(include.get(INCLUDED_MOD))) == slot), None)
            if on_slot is None:
                template[INCLUDES] = [*includes, {INCLUDED_MOD: collection.document[FORM_KEY], TEMPLATE_PICKS_ONE: True}]
            elif on_slot[INCLUDED_MOD] in keys or on_slot[INCLUDED_MOD] in slot_of:
                on_slot[INCLUDED_MOD] = collection.document[FORM_KEY]


def _by_slot(paintjobs: Mapping[str, Paintjob], keys: frozenset[str]) -> dict[str, tuple[str, ...]]:
    """By slot, the paintjobs, earliest first, on each slot where one of them changes how an item looks."""
    by_slot: dict[str, list[str]] = {}
    for key in sorted(keys, key=lambda key: paintjobs[key].order):
        by_slot.setdefault(paintjobs[key].slot, []).append(key)
    return {slot: tuple(slot_keys) for slot, slot_keys in by_slot.items() if not all(paintjobs[key].is_no_paint for key in slot_keys)}


def _collection(world: World, tier: str, slot: str, keys: tuple[str, ...]) -> medit.NewRecord:
    editor_id = f'{EDITOR_ID_PREFIX}{tier}_{world.records[slot].editor_id}_{zlib.crc32("|".join(keys).encode()):08X}'
    return medit.NewRecord(OMOD, {
        OBJECT_TYPE: COLLECTION_TYPE, FORM_KEY: patch_form_key(editor_id), EDITOR_ID: editor_id, **COLLECTION_FLAGS, ATTACH_POINT: slot,
        INCLUDES: [{INCLUDED_MOD: key, COLLECTION_PICKS_ONE: True} for key in keys]})


def _adding(item: JsonRecord, keywords: set[str], slots: set[str]) -> JsonRecord:
    """A copy of the item with the keywords and slots it lacks."""
    body = deepcopy(item)
    for field, added in ((KEYWORDS, keywords), (ATTACH_PARENT_SLOTS, slots)):
        held = body.get(field, [])
        body[field] = held + sorted(added - set(held))
    return body


def report(world: World, chosen: Table, claims: Claims) -> list[str]:
    """The build's report: each craft-only paintjob, then the counts."""
    given = frozenset().union(*chosen.values())
    craft_only = sorted((world.paintjobs[key] for key in claims.craft_only(chosen)), key=lambda paintjob: paintjob.order)
    counts = {
        'items': len(chosen), 'paintjobs given': len(given), 'paintjobs no item gets': len(world.paintjobs) - len(given),
        'craft only': len(craft_only)}
    return [
        *(f'Craft only: {paintjob.editor_id} "{paintjob.name}"' for paintjob in craft_only),
        f'{PLUGIN}: {", ".join(f"{count} {name}" for name, count in counts.items())}.']


def main() -> None:
    logging.basicConfig(level=logging.INFO, format='%(message)s')
    config = Config.load(CONFIG)
    world = with_no_paints(read(config))
    chosen = table(world)
    claims = claim(world, chosen, config)
    plugin = medit.make_patch_plugin(PLUGIN, MOD, records(world, chosen, claims), flags=[], replace=True)
    for diagnostic in plugin.diagnostics:
        log.warning('%s: %s', diagnostic.form_key, diagnostic.message)
    for line in report(world, chosen, claims):
        log.info(line)


if __name__ == '__main__':
    main()
