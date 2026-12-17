"""The load order without the patch, as the items the sorter tags and the naming rule groups that name them."""
import json
import tomllib
from collections.abc import Collection, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, replace
from itertools import batched
from pathlib import Path

import medit
from medit import JsonRecord

PLUGIN = 'LitR - Item Sorter.esp'
SCRIPTED_MERGES = Path(__file__).with_name('merges.toml')
BATCH = 500

WEAP, ARMO, ARMA, INNR, LVLI, OMOD, KYWD, QUST, MESG = 'weap', 'armo', 'arma', 'innr', 'lvli', 'omod', 'kywd', 'qust', 'mesg'
ALCH, AMMO, MISC, CMPO, BOOK, KEYM, NOTE = 'alch', 'ammo', 'misc', 'cmpo', 'book', 'keym', 'note'
REFR, COBJ, TRNS = 'refr', 'cobj', 'trns'
WEAPON, APPAREL, AID, JUNK, COMPONENT, AMMUNITION = 'weapon', 'apparel', 'aid', 'junk', 'component', 'ammo'
WRITING, KEY, HOLOTAPE, MISCELLANEOUS = 'book', 'key', 'holotape', 'misc'
KINDS = (WEAPON, APPAREL, AID, JUNK, COMPONENT, AMMUNITION, WRITING, KEY, HOLOTAPE, MISCELLANEOUS)
NAME = 'Name'
OVERRIDE_NAME = 'OverrideName'
VALUE = 'Value'
TARGET_LANGUAGE = 'TargetLanguage'
TRANSLATIONS = 'Values'
LANGUAGE = 'Language'
TRANSLATION = 'String'
KEYWORDS = 'Keywords'
INSTANCE_NAMING = 'InstanceNaming'
RULE_SETS = 'RuleSets'
NAMES = 'Names'
INDEX = 'Index'
OBJECT_TEMPLATES = 'ObjectTemplates'
DEFAULT = 'Default'
INCLUDES = 'Includes'
INCLUDED_MOD = 'Mod'
PROPERTIES = 'Properties'
PROPERTY = 'Property'
RECORD = 'Record'
FUNCTION_TYPE = 'FunctionType'
ADD = 'Add'
REMOVE = 'Remove'
FLAGS = 'Flags'
TEMPLATE = 'Template'
NOT_PLAYABLE = 'NotPlayable'
QUEST_ITEM, CRAFTED = 'Quest', 'Crafted'
HOLOTAPE_TYPES = {'HolotapeVoice': 'Voice', 'HolotapeTerminal': 'Terminal', 'HolotapeProgram': 'Program'}
FLAGS_BY_KIND = {
    AID: frozenset({'NoAutoCalc', 'FoodItem', 'Medicine', 'Poison'}),
    HOLOTAPE: frozenset({*HOLOTAPE_TYPES.values(), CRAFTED}),
    JUNK: frozenset({QUEST_ITEM}),
    MISCELLANEOUS: frozenset({QUEST_ITEM})}
MODEL = 'Model'
COMPONENTS = 'Components'
COMPONENT_PART = 'Component'
SCRAP_ITEM = 'ScrapItem'
PREVIEW_TRANSFORM = 'PreviewTransform'
WEIGHT = 'Weight'
HOLOTAPE_DATA = 'Data'
HOLOTAPE_TYPE = 'MutagenObjectType'
CREATED_OBJECT = 'CreatedObject'
ALIAS_QUEST_OBJECT = 'QuestObject'
FORCED_REFERENCE = 'ForcedReference'
BASE = 'Base'
MAJOR_FLAGS = 'MajorFlags'
NON_PLAYABLE = 'NonPlayable'
BIPED = 'BipedBodyTemplate'
BIPED_SLOTS = 'FirstPersonFlags'
SLOT_NAMES = frozenset({
    'HairTop', 'HairLong', 'FaceGenHead', 'Body', 'LeftHand', 'RightHand', 'TorsoUnderArmor', 'LeftArmUnderArmor',
    'RightArmUnderArmor', 'LeftLegUnderArmor', 'RightLegUnderArmor', 'TorsoArmor', 'LeftArmArmor', 'RightArmArmor', 'LeftLegArmor',
    'RightLegArmor', 'Headband', 'Eyes', 'Beard', 'Mouth', 'Neck', 'Ring', 'Scalp', 'Decapitation', 'Unnamed54', 'Unnamed55',
    'Unnamed56', 'Unnamed57', 'Unnamed58', 'Shield', 'Pipboy', 'FX'})
ARMATURES = 'Armatures'
ARMATURE = 'ArmorAddon'
RACE = 'Race'
ADDITIONAL_RACES = 'AdditionalRaces'
PLAYER_RACE = '013746:Fallout4.esm'
ENTRIES = 'Entries'
ENTRY = 'Data'
REFERENCE = 'Reference'
RECORD_FLAGS = 'MajorRecordFlagsRaw'
ALIASES = 'Aliases'
DISPLAY_NAME = 'DisplayName'
CREATED = 'CreateReferenceToObject'
OBJECT = 'Object'
SCRIPTS = 'Scripts'
VIRTUAL_MACHINE = 'VirtualMachineAdapter'
STRUCTS = 'Structs'
MEMBERS = 'Members'
MEMBER_NAME = 'Name'
MERGE_SOURCE = 'RulesetSource'
MERGE_DESTINATION = 'RulesetDestination'
SPAWN_LIST = 'LeveledListToSpawnFrom'
FORCED_INTO = 'AliasToForceItemInto'
ALIAS = 'Alias'
ALIAS_ID = 'ID'
MERGE = 'merge'
SOURCE, DESTINATION, REASON = 'source', 'destination', 'reason'
MOD_COLLECTION = 0x80


@dataclass(frozen=True)
class Record:
    """The winning copy of a record, without the patch."""
    form_key: str
    record_type: str
    editor_id: str
    body: JsonRecord


@dataclass(frozen=True)
class Item:
    """An item the player carries, of one of KINDS. keywords are the item's as it spawns: its own, with those its default object
    template's mods add or remove. naming_group is the naming rule group the game names it by at runtime, if any. flags are those
    FLAGS_BY_KIND gives its kind. slots are the biped slots an apparel item fills, and wearable is whether one of its armatures fits
    the player's race."""
    form_key: str
    kind: str
    editor_id: str
    name: str
    keywords: frozenset[str]
    naming_group: str | None
    flags: frozenset[str] = frozenset()
    preview_transform: str | None = None
    value: float = 0
    weight: float = 0
    slots: frozenset[str] = frozenset()
    wearable: bool = True


@dataclass(frozen=True)
class Merge:
    """A script's merge of one naming rule group into another, by EditorID, which the records cannot show."""
    source: str
    destination: str


@dataclass(frozen=True)
class NameRule:
    text: str
    keywords: frozenset[str]
    index: int


RuleSet = tuple[NameRule, ...]


@dataclass(frozen=True)
class NamingGroup:
    """sources are the groups a quest's script merges into this one, each rule set into the rule set at its position."""
    form_key: str
    editor_id: str
    rule_sets: tuple[RuleSet, ...]
    sources: frozenset[str] = frozenset()


@dataclass(frozen=True)
class NameOverride:
    """A name that replaces a unique item's own: a leveled list's override name, or the display name of a quest alias that creates
    the item or that a custom item script forces it into. editor_id is the record's that holds the name, and field the body's field
    that holds it. items are the weapons and apparel it names, as it replaces an instance's name, and not the ammo a list spawns
    beside them."""
    form_key: str
    editor_id: str
    field: str
    name: str
    items: frozenset[str]


@dataclass(frozen=True)
class World:
    """items are those the player carries: weapons, apparel, aid, ammo, junk and the components junk breaks into, books, keys,
    holotapes and other misc items. naming_groups are those a weapon or armor names, playable or not, and the groups merged into them.
    unplaced holds every other naming rule group. keyword_ids and transform_ids give each keyword's and preview transform's FormKey by
    its EditorID. records holds each winning record the patch may override."""
    items: Mapping[str, Item]
    naming_groups: Mapping[str, NamingGroup]
    unplaced: frozenset[str]
    name_overrides: Mapping[str, NameOverride]
    keyword_ids: Mapping[str, str]
    records: Mapping[str, Record]
    transform_ids: Mapping[str, str]


def resolve(records: Iterable[Record], scripted: Iterable[Merge] = ()) -> World:
    """The world, from the winning records and the merges scripts make."""
    by_key = {record.form_key: record for record in records}
    scrap_items = _scrap_items(by_key)
    items_by_flag = {QUEST_ITEM: _quest_items(by_key), CRAFTED: frozenset(
        crafted for record in by_key.values() if record.record_type == COBJ and (crafted := record.body.get(CREATED_OBJECT)))}
    items = {
        record.form_key: _item(record, kind, by_key, items_by_flag) for record in by_key.values()
        if (kind := _kind(record, scrap_items))}
    named = {record.body[INSTANCE_NAMING] for record in by_key.values() if record.record_type in (WEAP, ARMO) and record.body.get(INSTANCE_NAMING)}
    sources = _merges(by_key, scripted)
    placed = {key for key in named if _is_group(by_key, key)}
    placed |= {source for key in placed for source in sources.get(key, ())}
    groups = {key: _naming_group(by_key[key], sources.get(key, frozenset())) for key in placed}
    unplaced = frozenset(key for key, record in by_key.items() if record.record_type == INNR and key not in groups)
    instances = [key for key, item in items.items() if item.kind in (WEAPON, APPAREL)]
    overrides = {
        record.form_key: NameOverride(
            record.form_key, record.editor_id, OVERRIDE_NAME, name_text(record.body[OVERRIDE_NAME]), _spawned(record.form_key, by_key, instances))
        for record in by_key.values() if record.record_type == LVLI and name_text(record.body.get(OVERRIDE_NAME) or {})}
    overrides |= _alias_names(by_key, instances)
    return World(items, groups, unplaced, overrides, _ids(by_key, KYWD), by_key, _ids(by_key, TRNS))


def _ids(records: Mapping[str, Record], record_type: str) -> dict[str, str]:
    ids: dict[str, str] = {}
    for record in records.values():
        if record.record_type == record_type and record.editor_id:
            ids.setdefault(record.editor_id, record.form_key)
    return ids


def name_text(name: JsonRecord) -> str:
    """A localized plugin gives a name in each language."""
    target = name.get(TARGET_LANGUAGE)
    return name.get(VALUE) or next(
        (translation.get(TRANSLATION, '') for translation in name.get(TRANSLATIONS, []) if translation.get(LANGUAGE) == target), '')


def _scrap_items(records: Mapping[str, Record]) -> frozenset[str]:
    """The items the player carries components as: each component's scrap item that breaks into that component, as a mod may name
    another item, such as a loose mod."""
    return frozenset(
        scrap for record in records.values()
        if record.record_type == CMPO and (scrap := record.body.get(SCRAP_ITEM, '')) in records
        and any(part.get(COMPONENT_PART) == record.form_key for part in records[scrap].body.get(COMPONENTS) or []))


def _quest_object_aliases(records: Iterable[Record]) -> Iterator[JsonRecord]:
    for record in records:
        if record.record_type == QUST:
            yield from (alias for alias in record.body.get(ALIASES, []) if ALIAS_QUEST_OBJECT in (alias.get(FLAGS) or []))


def _quest_items(records: Mapping[str, Record]) -> frozenset[str]:
    """The items a quest alias flagged as a quest object creates, or forces as a placed reference."""
    found: set[str] = set()
    for alias in _quest_object_aliases(records.values()):
        created = (alias.get(CREATED) or {}).get(OBJECT)
        reference = records.get(alias.get(FORCED_REFERENCE) or '')
        found |= {created} if created else set()
        found |= {reference.body[BASE]} if reference is not None and reference.body.get(BASE) else set()
    return frozenset(found)


def _kind(record: Record, scrap_items: Collection[str]) -> str | None:
    """The kind of a record the player can carry. Aid with no model is a survival effect, which no inventory holds. A component's
    scrap item is the component as the player carries it."""
    body = record.body
    if not name_text(body.get(NAME) or {}):
        return None
    playable = NON_PLAYABLE not in (body.get(MAJOR_FLAGS) or [])
    if record.record_type == WEAP:
        return WEAPON if not body.get(TEMPLATE) and NOT_PLAYABLE not in (body.get(FLAGS) or []) else None
    if record.record_type == ARMO:
        return APPAREL if playable else None
    if record.record_type == AMMO:
        return AMMUNITION if playable else None
    if record.record_type == ALCH:
        return AID if body.get(MODEL) else None
    if record.record_type == CMPO or record.form_key in scrap_items:
        return COMPONENT
    if record.record_type == MISC:
        return JUNK if body.get(COMPONENTS) else MISCELLANEOUS
    return {BOOK: WRITING, KEYM: KEY, NOTE: HOLOTAPE}.get(record.record_type)


def _item(record: Record, kind: str, records: Mapping[str, Record], items_by_flag: Mapping[str, Collection[str]]) -> Item:
    body = record.body
    item = Item(
        record.form_key, kind, record.editor_id, name_text(body[NAME]), _spawned_keywords(body, records), body.get(INSTANCE_NAMING),
        _flags(record, kind, items_by_flag), body.get(PREVIEW_TRANSFORM), float(body.get(VALUE) or 0), float(body.get(WEIGHT) or 0))
    if kind != APPAREL:
        return item
    armatures = [records[armature].body for entry in body.get(ARMATURES) or [] if (armature := entry.get(ARMATURE)) in records]
    return replace(
        item, slots=frozenset((body.get(BIPED) or {}).get(BIPED_SLOTS) or []),
        wearable=any(PLAYER_RACE in {armature.get(RACE), *(armature.get(ADDITIONAL_RACES) or [])} for armature in armatures))


def _flags(record: Record, kind: str, items_by_flag: Mapping[str, Collection[str]]) -> frozenset[str]:
    body = record.body
    flags = set(body.get(FLAGS) or []) if kind == AID else set()
    if kind == HOLOTAPE and (holotape_type := HOLOTAPE_TYPES.get((body.get(HOLOTAPE_DATA) or {}).get(HOLOTAPE_TYPE, ''))):
        flags.add(holotape_type)
    flags |= {flag for flag, keys in items_by_flag.items() if record.form_key in keys}
    return frozenset(flags & FLAGS_BY_KIND.get(kind, frozenset()))


def _spawned_keywords(body: JsonRecord, records: Mapping[str, Record]) -> frozenset[str]:
    keywords = set(body.get(KEYWORDS) or [])
    for omod in _default_mods(body, records):
        for change in omod.body.get(PROPERTIES, []):
            if change.get(PROPERTY) != KEYWORDS or RECORD not in change:
                continue
            if change.get(FUNCTION_TYPE) == ADD:
                keywords.add(change[RECORD])
            elif change.get(FUNCTION_TYPE) == REMOVE:
                keywords.discard(change[RECORD])
    return frozenset(keywords)


def _default_mods(body: JsonRecord, records: Mapping[str, Record]) -> Iterator[Record]:
    templates = body.get(OBJECT_TEMPLATES) or []
    template = next((template for template in templates if template.get(DEFAULT)), templates[0] if templates else None)
    if template is None:
        return
    seen: set[str] = set()
    for include in template.get(INCLUDES, []):
        yield from _expanded(include.get(INCLUDED_MOD), records, seen)


def _expanded(form_key: str | None, records: Mapping[str, Record], seen: set[str]) -> Iterator[Record]:
    omod = records.get(form_key) if form_key else None
    if omod is None or omod.form_key in seen:
        return
    seen.add(omod.form_key)
    if int(omod.body.get(RECORD_FLAGS, 0)) & MOD_COLLECTION or omod.body.get(INCLUDES):
        for include in omod.body.get(INCLUDES, []):
            yield from _expanded(include.get(INCLUDED_MOD), records, seen)
    else:
        yield omod


def _is_group(records: Mapping[str, Record], form_key: str) -> bool:
    record = records.get(form_key)
    return record is not None and record.record_type == INNR


def _naming_group(record: Record, sources: frozenset[str]) -> NamingGroup:
    return NamingGroup(record.form_key, record.editor_id, tuple(
        tuple(NameRule(name_text(name.get(NAME) or {}), frozenset(name.get(KEYWORDS) or []), int(name.get(INDEX, 0)))
              for name in rule_set.get(NAMES, []))
        for rule_set in record.body.get(RULE_SETS, [])), sources)


def _merges(records: Mapping[str, Record], scripted: Iterable[Merge]) -> dict[str, frozenset[str]]:
    """Each group's sources, from the merge lists in quest scripts and the merges scripts make."""
    group_ids = {record.editor_id: key for key, record in records.items() if record.record_type == INNR}
    sources: dict[str, set[str]] = {}
    for merge in scripted:
        missing = [editor_id for editor_id in (merge.source, merge.destination) if editor_id not in group_ids]
        if missing:
            raise ValueError(f'{SCRIPTED_MERGES}: no plugin holds the naming rule groups {", ".join(missing)}.')
        sources.setdefault(group_ids[merge.destination], set()).add(group_ids[merge.source])
    for record in records.values():
        for members in _script_structs(record):
            source, destination = (members.get(name, {}).get(OBJECT) for name in (MERGE_SOURCE, MERGE_DESTINATION))
            if source and destination and _is_group(records, source) and _is_group(records, destination):
                sources.setdefault(destination, set()).add(source)
    return {key: frozenset(found) for key, found in sources.items()}


def _script_structs(record: Record) -> Iterator[dict[str, JsonRecord]]:
    """The members of each struct a quest's scripts hold, by name."""
    if record.record_type != QUST:
        return
    for script in (record.body.get(VIRTUAL_MACHINE) or {}).get(SCRIPTS, []):
        for script_property in script.get(PROPERTIES, []):
            for struct in script_property.get(STRUCTS) or []:
                yield {member.get(MEMBER_NAME): member for member in struct.get(MEMBERS, [])}


def _alias_names(records: Mapping[str, Record], items: Iterable[str]) -> dict[str, NameOverride]:
    """The display name of each quest alias that creates an item, or that a custom item script forces the item it spawns into."""
    quests = [record for record in records.values() if record.record_type == QUST]
    aliases = {(quest.form_key, alias.get(ALIAS_ID)): alias for quest in quests for alias in quest.body.get(ALIASES, [])}
    created: dict[str, set[str]] = {}
    for quest in quests:
        for alias in quest.body.get(ALIASES, []):
            message, made = alias.get(DISPLAY_NAME), (alias.get(CREATED) or {}).get(OBJECT)
            if message and made:
                created.setdefault(message, set()).add(made)
        for members in _script_structs(quest):
            into, spawned = members.get(FORCED_INTO, {}), members.get(SPAWN_LIST, {}).get(OBJECT)
            message = aliases.get((into.get(OBJECT), into.get(ALIAS)), {}).get(DISPLAY_NAME)
            if message and spawned:
                created.setdefault(message, set()).add(spawned)
    found: dict[str, NameOverride] = {}
    for key, objects in created.items():
        message = records.get(key)
        if message is None or message.record_type != MESG:
            continue
        spawned = frozenset().union(*(_spawned(made, records, items) for made in objects))
        found[key] = NameOverride(key, message.editor_id, NAME, name_text(message.body.get(NAME) or {}), spawned)
    return found


def _spawned(form_key: str, records: Mapping[str, Record], items: Iterable[str]) -> frozenset[str]:
    """The items a leveled list spawns, through the lists it holds."""
    known = set(items)
    found: set[str] = set()

    def walk(key: str, seen: frozenset[str]) -> None:
        if key in known:
            found.add(key)
            return
        record = records.get(key)
        if record is None or record.record_type != LVLI or key in seen:
            return
        for entry in record.body.get(ENTRIES, []):
            reference = entry.get(ENTRY, {}).get(REFERENCE)
            if reference:
                walk(reference, seen | {key})

    walk(form_key, frozenset())
    return frozenset(found)


def scripted_merges(path: Path = SCRIPTED_MERGES) -> tuple[Merge, ...]:
    with path.open('rb') as file:
        entries = tomllib.load(file).get(MERGE, [])
    if not isinstance(entries, list) or not all(
            isinstance(entry, dict) and all(isinstance(entry.get(field), str) and entry[field] for field in (SOURCE, DESTINATION, REASON))
            for entry in entries):
        raise ValueError(f'{path}: each {MERGE} needs a {SOURCE}, a {DESTINATION} and a {REASON}.')
    return tuple(Merge(entry[SOURCE], entry[DESTINATION]) for entry in entries)


def read(scripted: Iterable[Merge]) -> World:
    """The world as the record index holds the load order, without the patch."""
    quests = ' OR '.join(f"body::VARCHAR LIKE '%\"{text}\"%'" for text in (CREATED, MERGE_SOURCE, ALIAS_QUEST_OBJECT, SPAWN_LIST, DISPLAY_NAME))
    record_types = (WEAP, ARMO, ALCH, AMMO, MISC, CMPO, BOOK, KEYM, NOTE, ARMA, INNR, LVLI, OMOD, KYWD, MESG, COBJ, TRNS)
    records = [*_winners(record_types), *_winners((QUST,), f'({quests})')]
    forced = {alias[FORCED_REFERENCE] for alias in _quest_object_aliases(records) if alias.get(FORCED_REFERENCE)}
    references = [record for batch in batched(sorted(forced), BATCH) for record in _winners((REFR,), f'form_key IN ({_listed(batch)})')]
    return resolve([*records, *references], scripted)


def _literal(text: str) -> str:
    return "'" + text.replace("'", "''") + "'"


def _listed(texts: Iterable[str]) -> str:
    return ', '.join(_literal(text) for text in texts)


_WITHOUT_PATCH = f'is_active AND plugin <> {_literal(PLUGIN)}'
_WINNING = 'QUALIFY row_number() OVER (PARTITION BY form_key ORDER BY load_order_idx DESC) = 1'


def _winners(record_types: Sequence[str], condition: str = 'true') -> Iterator[Record]:
    where = f'{_WITHOUT_PATCH} AND record_type IN ({_listed(record_types)}) AND {condition}'
    form_keys = [row['form_key'] for row in medit.select(f'SELECT DISTINCT form_key FROM records WHERE {where}')]
    for batch in batched(form_keys, BATCH):
        rows = medit.select(
            f'SELECT form_key, record_type, editor_id, body FROM records WHERE {where} AND form_key IN ({_listed(batch)}) {_WINNING}')
        for row in rows:
            yield Record(row['form_key'], row['record_type'], row['editor_id'] or '', json.loads(row['body']))
