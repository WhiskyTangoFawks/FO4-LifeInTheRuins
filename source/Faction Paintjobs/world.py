"""The load order without the patch, as the paintjobs and items the patcher works on."""
import json
import re
import struct
import tomllib
import zlib
from collections.abc import Iterable, Iterator, Mapping, Sequence
from collections.abc import Set as AbstractSet
from dataclasses import dataclass, field
from itertools import batched
from pathlib import Path

import medit
from medit import JsonRecord

PLUGIN = 'Faction Paintjobs.esp'
EDITOR_ID_PREFIX = 'FPJ_'
FIRST_FORM_ID = 0x800
LAST_FORM_ID = 0xFFFFFF
CONFIG = Path(__file__).with_name('config.toml')
GAME_FACTIONS = 'game_factions'

OMOD, MSWP, WEAP, ARMO, ARMA, COBJ, KYWD, LVLI = 'omod', 'mswp', 'weap', 'armo', 'arma', 'cobj', 'kywd', 'lvli'
NPC, LVLN, OTFT, FACT, FURN = 'npc_', 'lvln', 'otft', 'fact', 'furn'
OBJECT_TYPE = 'MutagenObjectType'
NAME = 'Name'
TARGET_LANGUAGE = 'TargetLanguage'
TRANSLATIONS = 'Values'
LANGUAGE = 'Language'
TRANSLATION = 'String'
PROPERTIES = 'Properties'
PROPERTY = 'Property'
RECORD = 'Record'
MATERIAL_SWAPS = 'MaterialSwaps'
COLOR_REMAP = 'ColorRemappingIndex'
KEYWORDS = 'Keywords'
ATTACH_POINT = 'AttachPoint'
ATTACH_PARENT_SLOTS = 'AttachParentSlots'
TARGET_KEYWORDS = 'TargetOmodKeywords'
CREATED_OBJECT = 'CreatedObject'
INCLUDES = 'Includes'
INCLUDED_MOD = 'Mod'
OBJECT_TEMPLATES = 'ObjectTemplates'
ARMOR_ADDON = 'ArmorAddon'
ARMATURES = 'Armatures'
MODEL = 'Model'
MODEL_DATA = 'Data'
FUNCTION_TYPE = 'FunctionType'
ADD = 'Add'
REMOVE = 'Remove'
VALUE = 'Value'
DEFAULT = 'Default'
TEMPLATE = 'Template'
FLAGS = 'Flags'
SUBSTITUTIONS = 'Substitutions'
ORIGINAL_MATERIAL = 'OriginalMaterial'
REPLACEMENT_MATERIAL = 'ReplacementMaterial'
MODEL_FILE = 'File'
ADDON_INDEX = 'AddonIndex'
# Mutagen names a template's parent template index AddonIndex too, and leaves it out of a base template.
PARENT_TEMPLATE = ADDON_INDEX
RECORD_FLAGS = 'MajorRecordFlagsRaw'
ENTRIES = 'Entries'
ENTRY = 'Data'
REFERENCE = 'Reference'
FILTER_KEYWORDS = 'FilterKeywordChances'
FILTER_KEYWORD = 'FilterKeyword'
FACTIONS = 'Factions'
FACTION = 'Faction'
RANK = 'Rank'
ITEMS = 'Items'
ITEM = 'Item'
DEFAULT_OUTFIT = 'DefaultOutfit'
POWER_ARMOR_STAND = 'PowerArmorStand'
POWER_ARMOR = 'ArmorTypePower'
TEMPLATE_FLAGS = 'UseTemplateActors'
TRAIT_TEMPLATES = 'TemplateActors'
DEFAULT_TEMPLATE = 'DefaultTemplate'
FACTIONS_TEMPLATE = 'FactionsTemplate'
INVENTORY_TEMPLATE = 'InventoryTemplate'
USES_FACTIONS, USES_INVENTORY = 0x4, 0x100
# Mutagen gives an NPC's template flags as the flag's name when it is the only one, else as their sum in decimal.
TEMPLATE_FLAG_NAMES = {'Factions': USES_FACTIONS, 'Inventory': USES_INVENTORY}
MOD_COLLECTION = 0x80
NON_PLAYABLE_ARMOR = 0x4
NOT_PLAYABLE_WEAPON = 'NotPlayable'
MATERIAL_EXTENSIONS = (b'bgsm', b'bgem')
MODEL_DATA_VERSION = 4
BATCH = 500

# The reference fields by which a record places an item in the game or crafts it.
PLACING = re.compile(
    r'^(Entries\[\d+\]\.Data\.Reference|Base|CreatedObject|VirtualMachineAdapter\..*Object)$'
    r'|Items\[\d+\](\.Item\.Item)?$|CreateReferenceToObject\.Object$')

_MODEL_HEADER = struct.Struct('<5I')
_MODEL_ENTRY = struct.Struct('<I4sI')


def _archive_hash(text: str) -> int:
    """The CRC32 the game's archives and model data hash a path with: no initial or final inversion."""
    return zlib.crc32(text.encode(), 0xFFFFFFFF) ^ 0xFFFFFFFF


@dataclass(frozen=True)
class Material:
    """A material file by its folder and name, ignoring case and extension, as model data holds it."""
    folder: int
    name: int

    @classmethod
    def of_path(cls, path: str) -> 'Material':
        normal = path.replace('/', '\\').lower().lstrip('\\')
        if not normal.startswith('materials\\'):
            normal = 'materials\\' + normal
        folder, _, file = normal.rpartition('\\')
        return cls(_archive_hash(folder), _archive_hash(file.rsplit('.', 1)[0]))


@dataclass(frozen=True)
class Swap:
    original: Material
    replacement: str
    remap: float | None


@dataclass(frozen=True)
class Paintjob:
    form_key: str
    editor_id: str
    name: str
    slot: str
    target_keywords: frozenset[str]
    swaps: frozenset[Swap]
    remap: frozenset[float]
    other_effects: frozenset[str]
    load_rank: int
    removals: frozenset[Swap] = frozenset()

    @property
    def is_no_paint(self) -> bool:
        return not (self.swaps or self.removals or self.remap or self.other_effects)

    @property
    def order(self) -> tuple[int, str]:
        """Earliest loading first."""
        return self.load_rank, self.form_key


@dataclass(frozen=True)
class Template:
    """An object template: the keywords that pick it, the OMODs it includes, and the index of its parent, which a base template lacks."""
    keywords: frozenset[str] = frozenset()
    includes: frozenset[str] = frozenset()
    parent: int | None = None


@dataclass(frozen=True)
class Item:
    """An item with no object template has an empty default one, as the patch gives it."""
    form_key: str
    editor_id: str
    slots: frozenset[str]
    keywords: frozenset[str]
    materials: frozenset[Material]
    is_power_armor: bool = False
    templates: tuple[Template, ...] = (Template(),)

    @property
    def bases(self) -> list[int]:
        return [index for index, template in enumerate(self.templates) if template.parent is None]

    def picked(self, keywords: AbstractSet[str]) -> list[int]:
        """The base templates the keywords pick, else each base template."""
        return [index for index in self.bases if keywords & self.templates[index].keywords] or self.bases


@dataclass(frozen=True)
class LeveledList:
    """A leveled list: the items it can spawn, through the lists it holds too, the lists it holds that can spawn one, and the EditorIDs
    of its filter keywords."""
    form_key: str
    editor_id: str
    items: frozenset[str]
    held: frozenset[str] = frozenset()
    keywords: frozenset[str] = frozenset()


@dataclass(frozen=True)
class Faction:
    """A faction, or the epic tier: its keyword's EditorID where the load order has one, the words in the names of its leveled lists
    and of the paintjobs it claims, and the EditorIDs of its NPCs' game factions."""
    name: str
    keyword: str | None
    list_words: frozenset[str]
    paintjob_words: frozenset[str]
    game_factions: frozenset[str] = frozenset()


@dataclass(frozen=True)
class Config:
    combat_stats: frozenset[str]
    body_slots: frozenset[str]
    upgrade_slots: frozenset[str]
    default_words: frozenset[str]
    epic: Faction
    factions: tuple[Faction, ...]

    @classmethod
    def load(cls, path: Path) -> 'Config':
        with path.open('rb') as file:
            data = tomllib.load(file)
        return cls(
            *(frozenset(_strings(path, data, key)) for key in ('combat_stats', 'body_slots', 'upgrade_slots', 'default_words')),
            _faction(path, data['epic'], 'Epic'), tuple(_faction(path, faction, faction['name']) for faction in data['factions']))


def _faction(path: Path, data: dict[str, object], name: object) -> Faction:
    keyword = data.get('keyword')
    if not isinstance(name, str) or not isinstance(keyword, str | None):
        raise TypeError(f"{path}: a faction's name and keyword must be strings.")
    game_factions = _strings(path, data, GAME_FACTIONS) if GAME_FACTIONS in data else []
    return Faction(
        name, keyword, frozenset(_strings(path, data, 'lists')), frozenset(_strings(path, data, 'paintjobs')), frozenset(game_factions))


def _strings(path: Path, data: dict[str, object], key: str) -> list[str]:
    value = data[key]
    if not isinstance(value, list) or not all(isinstance(entry, str) for entry in value):
        raise ValueError(f'{path}: {key} must be a list of strings.')
    return value


@dataclass(frozen=True)
class Record:
    """The winning copy of a record, without the patch."""
    form_key: str
    record_type: str
    editor_id: str
    body: JsonRecord


@dataclass(frozen=True)
class World:
    """npc_factions gives each NPC's game factions by EditorID. gear gives, for each NPC, leveled NPC, outfit and furniture, the records
    an NPC's gear comes through: leveled lists and items, and other NPCs, leveled NPCs, outfits and the furniture of its power armor."""
    paintjobs: Mapping[str, Paintjob]
    items: Mapping[str, Item]
    recipes: Mapping[str, tuple[str, ...]]
    records: Mapping[str, Record]
    lists: Mapping[str, LeveledList] = field(default_factory=dict)
    npc_factions: Mapping[str, frozenset[str]] = field(default_factory=dict)
    gear: Mapping[str, frozenset[str]] = field(default_factory=dict)

    def slot_of(self, omod: str | None) -> str | None:
        record = self.records.get(omod) if omod else None
        return record.body.get(ATTACH_POINT) if record else None

    def suit(self, stand: str) -> dict[str, frozenset[str]]:
        """The power armor pieces the furniture's leveled lists spawn, each with the filter keywords on its way."""
        pieces: dict[str, frozenset[str]] = {}
        for key in self.gear.get(stand, frozenset()) & self.lists.keys():
            for item, keywords in self.spawned_with(key).items():
                if self.items[item].is_power_armor:
                    pieces[item] = pieces.get(item, frozenset()) | keywords
        return pieces

    def spawned_with(self, form_key: str) -> dict[str, frozenset[str]]:
        """The items a leveled list spawns, each with the filter keywords of the lists on its way."""
        found: dict[str, frozenset[str]] = {}

        def walk(key: str, keywords: frozenset[str], seen: frozenset[str]) -> None:
            if key in self.items:
                found[key] = found.get(key, frozenset()) | keywords
                return
            record = self.records.get(key)
            if record is None or record.record_type != LVLI or key in seen:
                return
            held = keywords | {chance[FILTER_KEYWORD] for chance in record.body.get(FILTER_KEYWORDS, []) if FILTER_KEYWORD in chance}
            for entry in _entries(record.body):
                walk(entry, held, seen | {key})

        walk(form_key, frozenset(), frozenset())
        return found


def made_editor_id(name: str, form_key: str) -> str:
    """The EditorID of a record the patch makes from another: the name, then the other's FormID, which keeps it apart from those of
    records with the same EditorID."""
    return f'{EDITOR_ID_PREFIX}{name}_{form_key.partition(":")[0]}'


def patch_form_key(editor_id: str) -> str:
    """A FormKey in the patch, the same in each build for the same EditorID."""
    return f'{FIRST_FORM_ID + zlib.crc32(editor_id.encode()) % (LAST_FORM_ID - FIRST_FORM_ID):06X}:{PLUGIN}'


def resolve(records: Iterable[Record], placed: frozenset[str], load_order: Sequence[str], config: Config) -> World:
    """The world, from the winning records, the FormKeys something places or crafts, and the plugins in load order."""
    by_key = {record.form_key: record for record in records}
    of_type: dict[str, list[Record]] = {}
    for record in by_key.values():
        of_type.setdefault(record.record_type, []).append(record)
    reader = _Reader(by_key, config, {plugin.lower(): rank for rank, plugin in enumerate(load_order)})
    recipes: dict[str, list[str]] = {}
    for recipe in of_type.get(COBJ, []):
        created = recipe.body.get(CREATED_OBJECT)
        if isinstance(created, str):
            recipes.setdefault(created, []).append(recipe.form_key)
    candidates = [paintjob for omod in of_type.get(OMOD, []) if omod.form_key in recipes and (paintjob := reader.paintjob(omod))]
    paint_slots = {paintjob.slot for paintjob in candidates if not paintjob.is_no_paint}
    paintjobs = {paintjob.form_key: paintjob for paintjob in candidates if paintjob.slot in paint_slots}
    items = {
        record.form_key: reader.item(record)
        for record in of_type.get(WEAP, []) + of_type.get(ARMO, [])
        if record.form_key in placed and _is_playable_untemplated(record)}
    game_factions = {record.editor_id for record in of_type.get(FACT, [])}
    if missing := sorted(frozenset().union(*(faction.game_factions for faction in config.factions)) - game_factions):
        raise ValueError(f'The load order has no game factions {missing}.')
    npcs = of_type.get(NPC, [])
    gear = npcs + of_type.get(LVLN, []) + of_type.get(OTFT, []) + of_type.get(FURN, [])
    return World(
        paintjobs, items, {key: tuple(recipes[key]) for key in paintjobs}, by_key, _lists(by_key, of_type.get(LVLI, []), items.keys()),
        _npc_factions(by_key, npcs), {record.form_key: gear_of(record) for record in gear})


def _lists(records: Mapping[str, Record], lists: Sequence[Record], items: AbstractSet[str]) -> dict[str, LeveledList]:
    entries = {record.form_key: set(_entries(record.body)) for record in lists}
    reached: dict[str, frozenset[str]] = {}

    def reach(form_key: str) -> frozenset[str]:
        if form_key not in reached:
            reached[form_key] = frozenset()
            held = entries[form_key]
            reached[form_key] = frozenset(held & items).union(*(reach(nested) for nested in held & entries.keys()))
        return reached[form_key]

    spawning = {record.form_key for record in lists if reach(record.form_key)}
    return {
        record.form_key: LeveledList(
            record.form_key, record.editor_id, reach(record.form_key), frozenset(entries[record.form_key] & spawning),
            _keyword_ids(records, record.body))
        for record in lists if record.form_key in spawning}


def _keyword_ids(records: Mapping[str, Record], body: JsonRecord) -> frozenset[str]:
    return frozenset(
        records[chance[FILTER_KEYWORD]].editor_id for chance in body.get(FILTER_KEYWORDS, []) if chance.get(FILTER_KEYWORD) in records)


def _npc_factions(records: Mapping[str, Record], npcs: Sequence[Record]) -> dict[str, frozenset[str]]:
    """An NPC's game factions are its own, else its template's. A leveled NPC's are its NPCs'. A negative rank keeps an NPC out of a
    faction."""
    found: dict[str, frozenset[str]] = {}

    def factions(form_key: str | None) -> frozenset[str]:
        record = records.get(form_key) if form_key else None
        if record is None:
            return frozenset()
        if record.form_key in found:
            return found[record.form_key]
        found[record.form_key] = frozenset()
        body = record.body
        if record.record_type == LVLN:
            held = frozenset().union(*(factions(entry) for entry in _entries(body)))
        elif _template_flags(body) & USES_FACTIONS:
            held = factions(trait_template(body, FACTIONS_TEMPLATE))
        else:
            held = frozenset(
                records[entry[FACTION]].editor_id for entry in body.get(FACTIONS, [])
                if entry.get(FACTION) in records and entry.get(RANK, 0) >= 0)
        found[record.form_key] = held
        return held

    return {npc.form_key: factions(npc.form_key) for npc in npcs}


def gear_of(record: Record) -> frozenset[str]:
    """What a leveled NPC, outfit or furniture holds. An NPC's items and outfit, else its template's, and its power armor's furniture."""
    body = record.body
    if record.record_type == LVLN:
        return frozenset(_entries(body))
    if record.record_type == OTFT:
        return frozenset(body.get(ITEMS, []))
    named = [trait_template(body, INVENTORY_TEMPLATE)] if _template_flags(body) & USES_INVENTORY else [
        *(entry.get(ITEM, {}).get(ITEM) for entry in body.get(ITEMS, [])), body.get(DEFAULT_OUTFIT)]
    return frozenset(key for key in [*named, body.get(POWER_ARMOR_STAND)] if key)


def _entries(body: JsonRecord) -> list[str]:
    return [entry[ENTRY][REFERENCE] for entry in body.get(ENTRIES, []) if REFERENCE in entry.get(ENTRY, {})]


def object_templates(body: JsonRecord) -> tuple[Template, ...]:
    return tuple(
        Template(
            frozenset(template.get(KEYWORDS, [])), frozenset(include[INCLUDED_MOD] for include in template.get(INCLUDES, []) if INCLUDED_MOD in include),
            template.get(PARENT_TEMPLATE))
        for template in body.get(OBJECT_TEMPLATES, [])) or (Template(),)


def _template_flags(body: JsonRecord) -> int:
    flags = str(body.get(TEMPLATE_FLAGS, 0))
    return int(flags) if flags.isdigit() else TEMPLATE_FLAG_NAMES.get(flags, 0)


def trait_template(body: JsonRecord, trait: str) -> str | None:
    """The template an NPC takes the trait from where its template flags say so: the trait's own, else its default template."""
    return body.get(TRAIT_TEMPLATES, {}).get(trait) or body.get(DEFAULT_TEMPLATE)


def _is_playable_untemplated(record: Record) -> bool:
    body = record.body
    if record.record_type == WEAP:
        return not body.get(TEMPLATE) and NOT_PLAYABLE_WEAPON not in body.get(FLAGS, [])
    return not body.get('TemplateArmor') and not int(body.get(RECORD_FLAGS, 0)) & NON_PLAYABLE_ARMOR


class _Reader:
    def __init__(self, records: Mapping[str, Record], config: Config, rank: Mapping[str, int]) -> None:
        self._records = records
        self._combat_stats = config.combat_stats
        keywords = [record for record in records.values() if record.record_type == KYWD]
        self._body_slots = frozenset(record.form_key for record in keywords if record.editor_id in config.body_slots)
        self._upgrade_slots = frozenset(record.form_key for record in keywords if record.editor_id in config.upgrade_slots)
        self._power_armor = frozenset(record.form_key for record in keywords if record.editor_id == POWER_ARMOR)
        self._rank = rank

    def paintjob(self, omod: Record) -> Paintjob | None:
        body = omod.body
        properties: list[JsonRecord] = body.get(PROPERTIES, [])
        names = {prop.get(PROPERTY) for prop in properties}
        attaches_model = body.get(MODEL, {}).get(MODEL_FILE) or ADDON_INDEX in names
        if _is_collection(body) or attaches_model or names & self._combat_stats or body.get(ATTACH_POINT) in self._upgrade_slots:
            return None
        swapping = [prop for prop in properties if prop.get(PROPERTY) == MATERIAL_SWAPS and prop.get(FUNCTION_TYPE) != REMOVE]
        removing = [prop for prop in properties if prop.get(PROPERTY) == MATERIAL_SWAPS and prop.get(FUNCTION_TYPE) == REMOVE]
        other_effects = frozenset(
            json.dumps({key: value for key, value in prop.items() if key != OBJECT_TYPE}, sort_keys=True)
            for prop in properties if prop.get(PROPERTY) not in (MATERIAL_SWAPS, COLOR_REMAP))
        if not names & {MATERIAL_SWAPS, COLOR_REMAP} and other_effects:
            return None
        swaps = frozenset(swap for prop in swapping for swap in self._swaps(prop.get(RECORD)))
        removals = frozenset(swap for prop in removing for swap in self._swaps(prop.get(RECORD)))
        remap = frozenset(float(prop[VALUE]) for prop in properties if prop.get(PROPERTY) == COLOR_REMAP)
        return Paintjob(
            omod.form_key, omod.editor_id, _name(body.get(NAME, {})), body.get(ATTACH_POINT, ''), frozenset(body.get(TARGET_KEYWORDS, [])),
            swaps, remap, other_effects, self._load_rank(omod.form_key), removals)

    def item(self, record: Record) -> Item:
        body = record.body
        templates: list[JsonRecord] = body.get(OBJECT_TEMPLATES, [])
        default = next((template for template in templates if template.get(DEFAULT)), templates[0] if templates else {})
        slots = set(body.get(ATTACH_PARENT_SLOTS, []))
        keywords = set(body.get(KEYWORDS, []))
        for omod in self._omods(default):
            slots.update(omod.body.get(ATTACH_PARENT_SLOTS, []))
            keywords.update(
                prop[RECORD] for prop in omod.body.get(PROPERTIES, [])
                if prop.get(PROPERTY) == KEYWORDS and prop.get(FUNCTION_TYPE) == ADD and RECORD in prop)
        armatures = [self._records[addon[ARMOR_ADDON]].body for addon in body.get(ARMATURES, []) if addon.get(ARMOR_ADDON) in self._records]
        parts = [omod.body for template in templates for omod in self._omods(template) if omod.body.get(ATTACH_POINT) in self._body_slots]
        materials = frozenset(material for model in [body, *armatures, *parts] for material in _model_materials(model))
        return Item(
            record.form_key, record.editor_id, frozenset(slots), frozenset(keywords), materials, bool(keywords & self._power_armor),
            object_templates(body))

    def _swaps(self, form_key: object) -> Iterator[Swap]:
        swap = self._records.get(form_key) if isinstance(form_key, str) else None
        for substitution in swap.body.get(SUBSTITUTIONS, []) if swap else []:
            original = substitution.get(ORIGINAL_MATERIAL)
            if original:
                remap = substitution.get(COLOR_REMAP)
                yield Swap(
                    Material.of_path(original), substitution.get(REPLACEMENT_MATERIAL, '').replace('/', '\\').lower(),
                    None if remap is None else float(remap))

    def _omods(self, template: JsonRecord) -> Iterator[Record]:
        for include in template.get(INCLUDES, []):
            yield from self._expanded(include.get(INCLUDED_MOD), set())

    def _expanded(self, form_key: str | None, seen: set[str]) -> Iterator[Record]:
        omod = self._records.get(form_key) if form_key else None
        if omod is None or omod.form_key in seen:
            return
        seen.add(omod.form_key)
        if _is_collection(omod.body):
            for include in omod.body.get(INCLUDES, []):
                yield from self._expanded(include.get(INCLUDED_MOD), seen)
        else:
            yield omod

    def _load_rank(self, form_key: str) -> int:
        return self._rank.get(form_key.partition(':')[2].lower(), len(self._rank))


def _name(name: JsonRecord) -> str:
    """A localized plugin gives a name in each language."""
    target = name.get(TARGET_LANGUAGE)
    return name.get(VALUE) or next(
        (translation.get(TRANSLATION, '') for translation in name.get(TRANSLATIONS, []) if translation.get(LANGUAGE) == target), '')


def _is_collection(body: JsonRecord) -> bool:
    return bool(int(body.get(RECORD_FLAGS, 0)) & MOD_COLLECTION or body.get(INCLUDES))


def _model_materials(node: object) -> Iterator[Material]:
    """The materials that each model in a record body names, read from its model data."""
    if isinstance(node, dict):
        data = node.get(MODEL_DATA)
        if MODEL_FILE in node and isinstance(data, str):
            yield from _data_materials(bytes.fromhex(data.removeprefix('0x')))
        for value in node.values():
            yield from _model_materials(value)
    elif isinstance(node, list):
        for value in node:
            yield from _model_materials(value)


def _data_materials(data: bytes) -> Iterator[Material]:
    if len(data) < _MODEL_HEADER.size:
        return
    version, _, _, _, materials = _MODEL_HEADER.unpack_from(data)
    if version != MODEL_DATA_VERSION:
        # Some models carry an older version whose layout is unknown. Their materials stay unread, and the item compares all swaps.
        return
    for name, extension, folder in _MODEL_ENTRY.iter_unpack(data[len(data) - materials * _MODEL_ENTRY.size:]):
        if extension in MATERIAL_EXTENSIONS:
            yield Material(folder, name)


def _literal(text: str) -> str:
    return "'" + text.replace("'", "''") + "'"


def _listed(texts: Iterable[str]) -> str:
    return ', '.join(_literal(text) for text in texts)


_WITHOUT_PATCH = f'is_active AND plugin <> {_literal(PLUGIN)}'
_WINNING = 'QUALIFY row_number() OVER (PARTITION BY form_key ORDER BY load_order_idx DESC) = 1'


def read(config: Config) -> World:
    """The world as the record index holds the load order, without the patch."""
    return resolve(_winners((OMOD, MSWP, WEAP, ARMO, ARMA, COBJ, KYWD, LVLI, NPC, LVLN, OTFT, FACT, FURN)), _placed(), _load_order(), config)


def _winners(record_types: Sequence[str]) -> Iterator[Record]:
    where = f'{_WITHOUT_PATCH} AND record_type IN ({_listed(record_types)})'
    form_keys = [row['form_key'] for row in medit.select(f'SELECT DISTINCT form_key FROM records WHERE {where}')]
    for batch in batched(form_keys, BATCH):
        rows = medit.select(
            f'SELECT form_key, record_type, editor_id, body FROM records WHERE {where} AND form_key IN ({_listed(batch)}) {_WINNING}')
        for row in rows:
            yield Record(row['form_key'], row['record_type'], row['editor_id'] or '', json.loads(row['body']))


def _placed() -> frozenset[str]:
    rows = medit.select(
        f'WITH winners AS (SELECT form_key, plugin FROM form_lookup WHERE {_WITHOUT_PATCH} {_WINNING}) '
        'SELECT DISTINCT target_form_key, field_path FROM form_references JOIN winners '
        'ON winners.form_key = source_form_key AND winners.plugin = source_plugin '
        f'WHERE is_active AND record_type IN ({_listed((LVLI, "cont", NPC, OTFT, "refr", "qust", COBJ))})')
    return frozenset(row['target_form_key'] for row in rows if PLACING.search(row['field_path']))


def _load_order() -> list[str]:
    rows = medit.select('SELECT plugin, min(load_order_idx) AS position FROM records WHERE is_active GROUP BY plugin ORDER BY position')
    return [row['plugin'] for row in rows]
