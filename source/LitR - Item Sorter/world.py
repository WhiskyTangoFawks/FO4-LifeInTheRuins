"""The load order without the patch, as the items the sorter tags and the naming rule groups that name them."""
import json
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from itertools import batched

import medit
from medit import JsonRecord

PLUGIN = 'LitR - Item Sorter.esp'
BATCH = 500

WEAP, INNR, LVLI, OMOD, KYWD, QUST, MESG = 'weap', 'innr', 'lvli', 'omod', 'kywd', 'qust', 'mesg'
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
ENTRIES = 'Entries'
ENTRY = 'Data'
REFERENCE = 'Reference'
RECORD_FLAGS = 'MajorRecordFlagsRaw'
ALIASES = 'Aliases'
DISPLAY_NAME = 'DisplayName'
CREATED = 'CreateReferenceToObject'
OBJECT = 'Object'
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
    """keywords are the item's as it spawns: its own, with those its default object template's mods add or remove. naming_group is the
    naming rule group the game names it by at runtime, if any."""
    form_key: str
    editor_id: str
    name: str
    keywords: frozenset[str]
    naming_group: str | None


@dataclass(frozen=True)
class NameRule:
    text: str
    keywords: frozenset[str]
    index: int


@dataclass(frozen=True)
class NamingGroup:
    form_key: str
    editor_id: str
    rule_sets: tuple[tuple[NameRule, ...], ...]


@dataclass(frozen=True)
class NameOverride:
    """A name that replaces a unique item's own: a leveled list's override name, or the display name of a quest alias that creates
    the item. field is the body's field that holds the name. items are those it names."""
    form_key: str
    field: str
    name: str
    items: frozenset[str]


@dataclass(frozen=True)
class World:
    """naming_groups are those a weapon names, playable or not. keyword_ids gives each keyword's FormKey by its EditorID. records holds
    each winning record the patch may override."""
    items: Mapping[str, Item]
    naming_groups: Mapping[str, NamingGroup]
    name_overrides: Mapping[str, NameOverride]
    keyword_ids: Mapping[str, str]
    records: Mapping[str, Record]


def resolve(records: Iterable[Record]) -> World:
    """The world, from the winning records."""
    by_key = {record.form_key: record for record in records}
    items = {record.form_key: _item(record, by_key) for record in by_key.values() if _is_playable_weapon(record)}
    named = {record.body.get(INSTANCE_NAMING) for record in by_key.values() if record.record_type == WEAP}
    groups = {key: _naming_group(by_key[key]) for key in named if key in by_key and by_key[key].record_type == INNR}
    overrides = {
        record.form_key: NameOverride(
            record.form_key, OVERRIDE_NAME, name_text(record.body[OVERRIDE_NAME]), _spawned(record.form_key, by_key, items.keys()))
        for record in by_key.values() if record.record_type == LVLI and name_text(record.body.get(OVERRIDE_NAME) or {})}
    overrides |= _alias_names(by_key, items.keys())
    keyword_ids: dict[str, str] = {}
    for record in by_key.values():
        if record.record_type == KYWD and record.editor_id:
            keyword_ids.setdefault(record.editor_id, record.form_key)
    return World(items, groups, overrides, keyword_ids, by_key)


def name_text(name: JsonRecord) -> str:
    """A localized plugin gives a name in each language."""
    target = name.get(TARGET_LANGUAGE)
    return name.get(VALUE) or next(
        (translation.get(TRANSLATION, '') for translation in name.get(TRANSLATIONS, []) if translation.get(LANGUAGE) == target), '')


def _is_playable_weapon(record: Record) -> bool:
    body = record.body
    return (record.record_type == WEAP and not body.get(TEMPLATE) and NOT_PLAYABLE not in body.get(FLAGS, [])
            and bool(name_text(body.get(NAME) or {})))


def _item(record: Record, records: Mapping[str, Record]) -> Item:
    body = record.body
    return Item(
        record.form_key, record.editor_id, name_text(body[NAME]), _spawned_keywords(body, records), body.get(INSTANCE_NAMING))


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


def _naming_group(record: Record) -> NamingGroup:
    return NamingGroup(record.form_key, record.editor_id, tuple(
        tuple(NameRule(name_text(name.get(NAME) or {}), frozenset(name.get(KEYWORDS) or []), int(name.get(INDEX, 0)))
              for name in rule_set.get(NAMES, []))
        for rule_set in record.body.get(RULE_SETS, [])))


def _alias_names(records: Mapping[str, Record], items: Iterable[str]) -> dict[str, NameOverride]:
    created: dict[str, set[str]] = {}
    for record in records.values():
        if record.record_type != QUST:
            continue
        for alias in record.body.get(ALIASES, []):
            message, made = alias.get(DISPLAY_NAME), (alias.get(CREATED) or {}).get(OBJECT)
            if message and made:
                created.setdefault(message, set()).add(made)
    found: dict[str, NameOverride] = {}
    for key, objects in created.items():
        message = records.get(key)
        if message is None or message.record_type != MESG:
            continue
        spawned = frozenset().union(*(_spawned(made, records, items) for made in objects))
        found[key] = NameOverride(key, NAME, name_text(message.body.get(NAME) or {}), spawned)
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


def read() -> World:
    """The world as the record index holds the load order, without the patch."""
    return resolve([*_winners((WEAP, INNR, LVLI, OMOD, KYWD, MESG)), *_winners((QUST,), f"body::VARCHAR LIKE '%\"{CREATED}\"%'")])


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
