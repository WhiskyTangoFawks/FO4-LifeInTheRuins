"""The patcher: builds the patch's records from the load order, as a World reads it, and the configuration."""
import json
import re
import zlib
from collections import Counter, defaultdict
from collections.abc import Iterable
from copy import deepcopy
from dataclasses import dataclass, replace
from typing import NamedTuple, Protocol

import medit

from config import Config

PLUGIN = 'Faction Paintjobs.esp'
FACTION = 'fact'
PAINTJOB = 'omod'
KEYWORD = 'kywd'
LEVELED_LIST = 'lvli'
NPC = 'npc_'
ITEM_TYPES = ('weap', 'armo')
OUTFIT = 'otft'
RECIPE = 'cobj'
MOD_ASSOCIATION = 'ModAssociation'
MATERIAL_SWAP = 'mswp'
ARMATURE = 'arma'
# A paintjob's attach point, by the words the load order's paint mods name theirs with.
PAINT_ATTACH_POINT = re.compile(r'paint|material|colou?r|skin|finish|mswp', re.IGNORECASE)
MATERIAL_SWAPS = 'MaterialSwaps'
FINISH_PROPERTIES = frozenset({MATERIAL_SWAPS, 'ColorRemappingIndex'})
PRICE = 'Value'
# What two paintjobs may differ in and still look and play the same.
NOT_EFFECTS = frozenset({
    'FormKey', 'EditorID', 'Name', 'Description', 'VersionControl', 'Version2', 'FormVersion', 'MajorRecordFlagsRaw',
    'Fallout4MajorRecordFlags', 'MajorFlags', 'TargetOmodKeywords', 'LooseMod'})
# A recipe condition no mod can make hold: GetRandomPercent gives 0 to 99. Mutagen writes a comparison value of 0 by leaving it out.
NEVER = {
    'MutagenObjectType': 'ConditionFloat', 'CompareOperator': 'LessThan',
    'Data': {'MutagenObjectType': 'FunctionConditionData', 'Function': 'GetRandomPercent'}}
# What the game's own faction lists carry for a keyword that always applies: 506 of Fallout4.esm's lists, and Nuka-World's
# DLC04_LL_HandMadeGun_Operators_Boss for DLC04_if_tmp_Operators_Restricted.
CHANCE_ALWAYS = 2.3283064370807974e-08
NON_WORD = re.compile(r'\W')
MOD_COLLECTION = 0x80
FIRST_FORM_ID = 0x800
LAST_FORM_ID = 0xFFFFFF


@dataclass(frozen=True)
class Record:
    """The copy of a record that wins in the load order, without the patch. The document is Mutagen's, as the index holds it:
    its shape is unverified here, and a compile refuses the patch's records that it does not accept."""
    form_key: str
    editor_id: str | None
    record_type: str
    document: medit.JsonRecord


class World(Protocol):
    def resolve(self, name: str) -> str | None: ...

    def record(self, form_key: str) -> Record | None: ...

    def of_type(self, record_type: str) -> Iterable[Record]: ...

    def load_order(self) -> list[str]:
        """The active plugins, losing first."""
        ...


class UnresolvedNames(Exception):
    def __init__(self, names: list[str]) -> None:
        super().__init__(f'The load order has none of these names the configuration holds: {", ".join(names)}.')
        self.names = names


@dataclass(frozen=True)
class _Faction:
    name: str
    game_factions: frozenset[str]
    name_patterns: tuple[re.Pattern[str], ...]
    paintjobs: tuple[Record, ...]
    existing_keyword: str | None


class _Respect(NamedTuple):
    """One thing an NPC can take from a template: the template flag's bit and name, and the link that names the template."""
    flag: int
    flag_name: str
    link: str


FACTIONS = _Respect(0x4, 'Factions', 'FactionsTemplate')
INVENTORY = _Respect(0x100, 'Inventory', 'InventoryTemplate')


class _Look(NamedTuple):
    """How a paintjob looks and plays on an item: each original material it substitutes, with the replacement and its colour
    remap index, and the rest of the record, price aside."""
    substitutions: frozenset[tuple[str, tuple[str, float | None]]]
    effects: str


class Built(NamedTuple):
    records: list[medit.JsonRecord | medit.NewRecord]
    warnings: list[str]


def build(config: Config, world: World) -> Built:
    return _Build(config, world).built()


class _Build:
    def __init__(self, config: Config, world: World) -> None:
        self.world = world
        self.warnings: list[str] = []
        self.new_records: dict[str, medit.NewRecord] = {}
        self.overrides: dict[str, medit.JsonRecord] = {}
        self.reached: dict[str, frozenset[str]] = {}
        self.templated: set[tuple[str, str]] = set()
        self.items = {item.form_key: item for record_type in ITEM_TYPES for item in world.of_type(record_type)}
        self.known = {record.form_key: record for record_type in (KEYWORD, MATERIAL_SWAP, ARMATURE) for record in world.of_type(record_type)}
        self.stand_ins: dict[tuple[str, str], Record] = {}
        self.carriers = Counter(keyword for item in self.items.values() for keyword in item.document.get('Keywords', []))
        self._one_per_finish()
        self.factions = self._uncontested(self._resolve(config))
        self.fitting = {faction.name: self._fitting(faction) for faction in self.factions}
        self._distribute_to_npcs()

    def built(self) -> Built:
        new = sorted(self.new_records.values(), key=lambda made: made.document['EditorID'])
        return Built([*new, *(self.overrides[form_key] for form_key in sorted(self.overrides))], self.warnings)

    def _resolve(self, config: Config) -> list[_Faction]:
        unresolved: list[str] = []
        factions = []
        for faction in config.factions:
            game_factions = self._records(faction.game_factions, FACTION, unresolved)
            paintjobs = self._records(faction.paintjobs, PAINTJOB, unresolved)
            keywords = self._records((faction.keyword,) if faction.keyword else (), KEYWORD, unresolved)
            factions.append(_Faction(
                faction.name, frozenset(record.form_key for record in game_factions),
                tuple(re.compile(pattern) for pattern in faction.name_patterns), tuple(paintjobs),
                keywords[0].form_key if keywords else None))
        if unresolved:
            raise UnresolvedNames(unresolved)
        return factions

    def _records(self, names: Iterable[str], record_type: str, unresolved: list[str]) -> list[Record]:
        found = []
        for name in names:
            form_key = self.world.resolve(name)
            record = None if form_key is None else self.world.record(form_key)
            if record is None or record.record_type != record_type:
                unresolved.append(name)
            else:
                found.append(record)
        return found

    def _uncontested(self, factions: list[_Faction]) -> list[_Faction]:
        factions = [
            replace(faction, paintjobs=tuple({paintjob.form_key: paintjob for paintjob in faction.paintjobs}.values()))
            for faction in factions]
        claimed_by: dict[str, list[str]] = defaultdict(list)
        for faction in factions:
            for paintjob in faction.paintjobs:
                claimed_by[paintjob.form_key].append(faction.name)
        contested = {key for key, names in claimed_by.items() if len(names) > 1}
        for paintjob in (paintjob for faction in factions for paintjob in faction.paintjobs if paintjob.form_key in contested):
            self.warnings.append(f'{_name(paintjob)} is listed by {" and ".join(claimed_by[paintjob.form_key])}: it goes to neither.')
        return [
            replace(faction, paintjobs=tuple(paintjob for paintjob in faction.paintjobs if paintjob.form_key not in contested))
            for faction in factions]

    def _fitting(self, faction: _Faction) -> dict[str, list[Record]]:
        """Each item the faction's paintjobs fit, with the paintjob that stays on it in place of each of theirs."""
        fitting = {
            key: fits for key, item in self.items.items()
            if item.document.get('ObjectTemplates') and (fits := [paintjob for paintjob in faction.paintjobs if _fits(item, paintjob)])}
        for paintjob in faction.paintjobs:
            if not any(paintjob in fits for fits in fitting.values()):
                self.warnings.append(f'{faction.name}: no item takes {_name(paintjob)}.')
        if not fitting:
            self.warnings.append(f'{faction.name}: no item takes any of its paintjobs.')
        return {key: self._staying(key, fits) for key, fits in fitting.items()}

    def _staying(self, form_key: str, paintjobs: list[Record]) -> list[Record]:
        """The paintjobs that stay on the item in place of these, once each."""
        staying = (self.stand_ins.get((form_key, paintjob.form_key), paintjob) for paintjob in paintjobs)
        return list({paintjob.form_key: paintjob for paintjob in staying}.values())

    def _distribute_to_npcs(self) -> None:
        npcs = {npc.form_key: npc for npc in self.world.of_type(NPC)}
        claims = {key: claiming for key, npc in npcs.items() if (claiming := self._claiming(npc, npcs))}
        heirs: dict[str, list[Record]] = defaultdict(list)
        for npc in npcs.values():
            holder = _inventory_holder(npc, npcs)
            if holder is not None and holder.form_key != npc.form_key:
                heirs[holder.form_key].append(npc)
        for form_key, factions in claims.items():
            holder = _inventory_holder(npcs[form_key], npcs)
            if holder is None or holder.form_key != form_key:
                self._leave_to_holder(npcs[form_key], holder, claims, factions)
            elif outsider := next((heir for heir in heirs[form_key] if claims.get(heir.form_key) != factions), None):
                if self._draws_fitting(npcs[form_key], factions[0]):
                    self.warnings.append(
                        f'{_name(outsider)} takes its inventory from {_name(npcs[form_key])}, a template of '
                        f'{_names(factions)}, and is not one of them: the template is left.')
            else:
                self._distribute(npcs[form_key], factions)

    def _leave_to_holder(self, npc: Record, holder: Record | None, claims: dict[str, list[_Faction]], factions: list[_Faction]) -> None:
        if holder is not None and claims.get(holder.form_key) == factions:
            return
        if holder is None or self._draws_fitting(holder, factions[0]):
            self.warnings.append(
                f'{_name(npc)} of {_names(factions)} takes its inventory from '
                f'{"a template that is no NPC" if holder is None else _name(holder)}, which is not one of them: it is left.')

    def _claiming(self, npc: Record, npcs: dict[str, Record]) -> list[_Faction]:
        belongs_to = _factions_of(npc, npcs)
        return [
            faction for faction in self.factions
            if faction.paintjobs and (
                bool(belongs_to & faction.game_factions) if belongs_to
                else any(pattern.search(npc.editor_id or '') for pattern in faction.name_patterns))]

    def _keyword(self, faction: _Faction) -> str:
        if faction.existing_keyword is not None:
            return faction.existing_keyword
        return self._new_keyword(f'if_tmp_{faction.name}', 'InstantiationFilter')

    def _new_keyword(self, editor_id: str, keyword_type: str) -> str:
        return self._new(editor_id, KEYWORD, {'Color': '#00FFFFFF', 'Type': keyword_type}).document['FormKey']

    def _new(self, editor_id: str, record_type: str, fields: medit.JsonRecord) -> medit.NewRecord:
        """The record that editor ID names, made once."""
        form_key = _form_key(editor_id)
        held = self.new_records.get(form_key)
        if held is None:
            kind = {'MutagenObjectType': fields['MutagenObjectType']} if 'MutagenObjectType' in fields else {}
            document = {**kind, 'FormKey': form_key, 'EditorID': editor_id, **fields}
            held = self.new_records[form_key] = medit.NewRecord(record_type, document)
        elif held.document['EditorID'] != editor_id:
            raise ValueError(f'{editor_id} and {held.document["EditorID"]} share the FormKey {form_key}.')
        return held

    def _distribute(self, npc: Record, factions: list[_Faction]) -> None:
        if len(factions) > 1:
            self.warnings.append(f'{_name(npc)} belongs to {_names(factions)}: it gets neither.')
            return
        self._wrap_lists(npc, factions[0])

    def _wrap_lists(self, npc: Record, faction: _Faction) -> None:
        document = deepcopy(npc.document)
        for entry in document.get('Items', []):
            entry['Item']['Item'] = self._replacement(entry['Item']['Item'], faction)
        if 'DefaultOutfit' in document:
            document['DefaultOutfit'] = self._outfit(document['DefaultOutfit'], faction)
        if document != npc.document:
            self.overrides[npc.form_key] = document

    def _draws_fitting(self, npc: Record, faction: _Faction) -> bool:
        draws = [entry['Item']['Item'] for entry in npc.document.get('Items', [])]
        outfit = self.world.record(npc.document['DefaultOutfit']) if 'DefaultOutfit' in npc.document else None
        if outfit is not None and outfit.record_type == OUTFIT:
            draws.extend(outfit.document.get('Items', []))
        return any(self._reach(form_key) & self.fitting[faction.name].keys() for form_key in draws)

    def _replacement(self, shared: str, faction: _Faction) -> str:
        fitting = self.fitting[faction.name]
        taken = self._reach(shared) & fitting.keys()
        if not taken:
            return shared
        self._give_templates(taken, faction, fitting)
        return shared if self._carries_keyword(shared, faction) else self._wrapper(shared, faction)

    def _outfit(self, form_key: str, faction: _Faction) -> str:
        record = self.world.record(form_key)
        if record is None or record.record_type != OUTFIT:
            return form_key
        items = record.document.get('Items', [])
        replaced = [self._replacement(item, faction) for item in items]
        if replaced == items:
            return form_key
        return self._new(f'{self._identifier(form_key)}_{faction.name}', OUTFIT, {'Items': replaced}).document['FormKey']

    def _carries_keyword(self, form_key: str, faction: _Faction) -> bool:
        record = self.world.record(form_key)
        chances = [] if record is None else record.document.get('FilterKeywordChances', [])
        return faction.existing_keyword is not None and any(chance['FilterKeyword'] == faction.existing_keyword for chance in chances)

    def _identifier(self, form_key: str) -> str:
        record = self.world.record(form_key)
        return _word_safe(_name(record) if record is not None else form_key)

    def _wrapper(self, shared: str, faction: _Faction) -> str:
        wrapper = self._new(f'{self._identifier(shared)}_{faction.name}', LEVELED_LIST, {
            'MaxCount': 0, 'Flags': ['UseAll'],
            'Entries': [{'Data': {'Level': 1, 'Reference': shared, 'Count': 1}}],
            'FilterKeywordChances': [{'FilterKeyword': self._keyword(faction), 'Chance': CHANCE_ALWAYS}]})
        return wrapper.document['FormKey']

    def _reach(self, form_key: str) -> frozenset[str]:
        if form_key not in self.reached:
            self.reached[form_key] = frozenset()
            record = self.world.record(form_key)
            if record is None:
                reached: frozenset[str] = frozenset()
            elif record.record_type in ITEM_TYPES:
                reached = frozenset({form_key})
            elif record.record_type == LEVELED_LIST:
                reached = frozenset().union(*(self._reach(entry['Data']['Reference']) for entry in record.document.get('Entries', [])))
            else:
                reached = frozenset()
            self.reached[form_key] = reached
        return self.reached[form_key]

    def _give_templates(self, taken: Iterable[str], faction: _Faction, fitting: dict[str, list[Record]]) -> None:
        for form_key in sorted(taken):
            if (faction.name, form_key) in self.templated:
                continue
            self.templated.add((faction.name, form_key))
            item = self.items[form_key]
            document = self._item_document(form_key)
            by_attach_point: dict[str, list[Record]] = defaultdict(list)
            for paintjob in fitting[form_key]:
                by_attach_point[paintjob.document['AttachPoint']].append(paintjob)
            modcols = {attach_point: self._modcol(faction, attach_point, paintjobs) for attach_point, paintjobs in by_attach_point.items()}
            keyword = self._keyword(faction)
            templates = document['ObjectTemplates']
            keyed = [template for template in templates if keyword in template.get('Keywords', [])]
            if keyed:
                for template in keyed:
                    self._add_modcols(template, modcols)
            else:
                includes = [{'Mod': modcol, 'DontUseAll': True} for modcol in modcols.values()]
                standing = [index for index, template in enumerate(templates) if 'AddonIndex' not in template]
                templates.extend({'AddonIndex': index, 'Keywords': [keyword], 'Includes': deepcopy(includes)} for index in standing)
            if document != item.document:
                self.overrides[form_key] = document

    def _add_modcols(self, template: medit.JsonRecord, modcols: dict[str, str]) -> None:
        covered = {self._attach_point(include['Mod']) for include in template.get('Includes', [])}
        for attach_point, modcol in modcols.items():
            if attach_point not in covered:
                template.setdefault('Includes', []).append({'Mod': modcol, 'DontUseAll': True})

    def _attach_point(self, form_key: str) -> str | None:
        record = self.world.record(form_key)
        return None if record is None else record.document.get('AttachPoint')

    def _modcol(self, faction: _Faction, attach_point: str, paintjobs: list[Record]) -> str:
        names = sorted(paintjob.form_key for paintjob in paintjobs)
        editor_id = f'modcol_{faction.name}_{self._identifier(attach_point)}_{zlib.crc32(",".join(names).encode()):08X}'
        return self._new(editor_id, PAINTJOB, {
            'MutagenObjectType': 'ObjectModification', 'MajorRecordFlagsRaw': MOD_COLLECTION,
            'Fallout4MajorRecordFlags': [hex(MOD_COLLECTION)], 'MajorFlags': [hex(MOD_COLLECTION)],
            'Name': {'TargetLanguage': 'English', 'Value': faction.name}, 'AttachPoint': attach_point,
            'Includes': [{'Mod': paintjob.form_key, 'DoNotUseAll': True} for paintjob in paintjobs]}).document['FormKey']

    def _one_per_finish(self) -> None:
        """On each item, of the paintjobs that look the same on it, the one that loads earliest stays: the others' recipes go off
        when they stay on no item."""
        recipes: dict[str, list[Record]] = defaultdict(list)
        for recipe in self.world.of_type(RECIPE):
            if 'CreatedObject' in recipe.document:
                recipes[recipe.document['CreatedObject']].append(recipe)
        object_mods = list(self.world.of_type(PAINTJOB))
        parts: dict[str, list[Record]] = defaultdict(list)
        paintjobs: dict[str, list[Record]] = defaultdict(list)
        for object_mod in object_mods:
            parts[object_mod.document.get('AttachPoint', '')].append(object_mod)
            if object_mod.form_key in recipes and self._is_paintjob(object_mod):
                paintjobs[object_mod.document['AttachPoint']].append(object_mod)
        order = {plugin.lower(): index for index, plugin in enumerate(self.world.load_order())}
        reaching: dict[str, set[str]] = defaultdict(set)
        stays: dict[str, set[str]] = defaultdict(set)
        for item in self.items.values():
            fitting = [
                paintjob for slot in item.document.get('AttachParentSlots', []) for paintjob in paintjobs[slot] if _fits(item, paintjob)]
            materials = self._materials(item, parts) if len(fitting) > 1 else frozenset()
            looks: dict[_Look, list[Record]] = defaultdict(list)
            for paintjob in fitting:
                reaching[paintjob.form_key].add(item.form_key)
                looks[self._look(paintjob, materials)].append(paintjob)
            for alike in looks.values():
                staying = min(alike, key=lambda paintjob: _rank(paintjob.form_key, order))
                stays[staying.form_key].add(item.form_key)
                self.stand_ins.update(((item.form_key, paintjob.form_key), staying) for paintjob in alike)
        for form_key in reaching.keys() - stays.keys():
            for recipe in recipes[form_key]:
                self.overrides[recipe.form_key] = {**deepcopy(recipe.document), 'Conditions': [deepcopy(NEVER)]}
        for paintjob in (paintjob for listed in paintjobs.values() for paintjob in listed):
            if stays[paintjob.form_key] and stays[paintjob.form_key] != reaching[paintjob.form_key]:
                self._narrow(paintjob, stays[paintjob.form_key], reaching[paintjob.form_key] - stays[paintjob.form_key])

    def _narrow(self, paintjob: Record, staying: set[str], left: set[str]) -> None:
        """Targets the paintjob at the items it stays on, by a keyword they share and the items it leaves lack: their own
        mod association keyword when one does, the fewest items carrying it, or else one made for it."""
        def keywords(form_key: str) -> set[str]:
            return set(self._item_document(form_key).get('Keywords', []))
        targets = paintjob.document.get('TargetOmodKeywords', [])
        shared = set.intersection(*(keywords(form_key) for form_key in staying)) - set(targets)
        own = [
            keyword for keyword in shared - set().union(*(keywords(form_key) for form_key in left))
            if keyword in self.known and self.known[keyword].document.get('Type') == MOD_ASSOCIATION]
        if own:
            keyword = min(own, key=lambda keyword: (self.carriers[keyword], keyword))
        else:
            keyword = self._new_keyword(f'ma_{_word_safe(paintjob.form_key)}', MOD_ASSOCIATION)
            for form_key in sorted(staying):
                document = self._item_document(form_key)
                document['Keywords'] = [*document.get('Keywords', []), keyword]
                self.overrides[form_key] = document
        self.overrides[paintjob.form_key] = {**deepcopy(paintjob.document), 'TargetOmodKeywords': [*targets, keyword]}

    def _item_document(self, form_key: str) -> medit.JsonRecord:
        return self.overrides.get(form_key) or deepcopy(self.items[form_key].document)

    def _is_paintjob(self, record: Record) -> bool:
        attach_point = self.known.get(record.document.get('AttachPoint', ''))
        return (
            attach_point is not None and bool(PAINT_ATTACH_POINT.search(attach_point.editor_id or ''))
            and any(entry.get('Property') in FINISH_PROPERTIES for entry in record.document.get('Properties', [])))

    def _materials(self, item: Record, parts: dict[str, list[Record]]) -> frozenset[tuple[int, int]]:
        """The materials of the item's models, its armatures' models, and the models of the parts that attach to it and to them."""
        models = [item.document.get('Model'), *(gendered.get('Model') for gendered in item.document.get('WorldModel', {}).values())]
        for armature in item.document.get('Armatures', []):
            addon = self.known.get(armature['ArmorAddon'])
            models.extend([] if addon is None else addon.document.get('WorldModel', {}).values())
        keywords = set(item.document.get('Keywords', []))
        slots = list(item.document.get('AttachParentSlots', []))
        seen = set(slots)
        while slots:
            for attached in parts[slots.pop()]:
                if set(attached.document.get('TargetOmodKeywords', [])) <= keywords:
                    models.append(attached.document.get('Model'))
                    slots.extend(slot for slot in attached.document.get('AttachParentSlots', []) if slot not in seen)
                    seen.update(attached.document.get('AttachParentSlots', []))
        return frozenset().union(*(_model_materials(model) for model in models))

    def _look(self, paintjob: Record, materials: frozenset[tuple[int, int]]) -> _Look:
        """On an item of those materials: the paintjob's substitutions of them, or all of them when the item lists none."""
        substitutions: dict[str, tuple[str, float | None]] = {}
        for entry in paintjob.document.get('Properties', []):
            swapped = self.known.get(entry.get('Record', '')) if entry.get('Property') == MATERIAL_SWAPS else None
            for substitution in [] if swapped is None else swapped.document.get('Substitutions', []):
                substitutions[_material(substitution['OriginalMaterial'])] = (
                    _material(substitution.get('ReplacementMaterial', '')), substitution.get('ColorRemappingIndex'))
        shown = {original: replacement for original, replacement in substitutions.items() if _material_key(original) in materials}
        effects = {key: value for key, value in paintjob.document.items() if key not in NOT_EFFECTS}
        effects['Properties'] = sorted(
            json.dumps(entry, sort_keys=True) for entry in paintjob.document.get('Properties', [])
            if entry.get('Property') not in {MATERIAL_SWAPS, PRICE})
        return _Look(frozenset((shown or substitutions).items()), json.dumps(effects, sort_keys=True))


def _material(path: str) -> str:
    return path.replace('/', '\\').lower().removeprefix('materials\\')


def _material_key(material: str) -> tuple[int, int]:
    """The key a model's data gives the material: the CRC of its stem, and of its folder under materials."""
    folder, _, name = f'materials\\{material}'.rpartition('\\')
    return _crc(name.rsplit('.', 1)[0]), _crc(folder)


def _crc(text: str) -> int:
    """The CRC32 that archives and model data use: the standard polynomial, from 0, with no final inversion."""
    return zlib.crc32(text.encode(), 0xFFFFFFFF) ^ 0xFFFFFFFF


def _model_materials(model: medit.JsonRecord | None) -> frozenset[tuple[int, int]]:
    """The materials a model's data lists: 12-byte entries of the stem's CRC, the extension, and the folder's CRC."""
    data = (model or {}).get('Data', '')
    raw = bytes.fromhex(data.removeprefix('0x')) if isinstance(data, str) else b''
    return frozenset(
        (int.from_bytes(raw[offset:offset + 4], 'little'), int.from_bytes(raw[offset + 8:offset + 12], 'little'))
        for offset in range(0, len(raw) - 11, 4) if raw[offset + 4:offset + 8] == b'bgsm')


def _rank(form_key: str, order: dict[str, int]) -> tuple[int, int]:
    local_id, plugin = form_key.split(':', 1)
    return order[plugin.lower()], int(local_id, 16)


def _fits(item: Record, paintjob: Record) -> bool:
    return (
        paintjob.document.get('AttachPoint') in item.document.get('AttachParentSlots', [])
        and set(paintjob.document.get('TargetOmodKeywords', [])) <= set(item.document.get('Keywords', [])))


def _word_safe(text: str) -> str:
    return NON_WORD.sub('_', text)


def _names(factions: list[_Faction]) -> str:
    return ' and '.join(faction.name for faction in factions)


def _name(record: Record) -> str:
    return record.editor_id or record.form_key


def _form_key(editor_id: str) -> str:
    span = LAST_FORM_ID - FIRST_FORM_ID
    return f'{FIRST_FORM_ID + zlib.crc32(editor_id.encode()) % span:06X}:{PLUGIN}'


def _holder(npc: Record, npcs: dict[str, Record], respect: _Respect) -> Record | None:
    """The NPC that has what the NPC takes from its templates, as its template flags say, or none when a template is no NPC."""
    seen = {npc.form_key}
    while (template := _template(npc, respect)) is not None:
        if template in seen or template not in npcs:
            return None
        seen.add(template)
        npc = npcs[template]
    return npc


def _template(npc: Record, respect: _Respect) -> str | None:
    flags = str(npc.document.get('UseTemplateActors', ''))
    taken = bool(int(flags) & respect.flag) if flags.isdigit() else respect.flag_name in {name.strip() for name in flags.split(',')}
    return (npc.document.get('TemplateActors', {}).get(respect.link) or npc.document.get('DefaultTemplate')) if taken else None


def _factions_of(npc: Record, npcs: dict[str, Record]) -> frozenset[str]:
    holder = _holder(npc, npcs, FACTIONS)
    return frozenset() if holder is None else frozenset(entry['Faction'] for entry in holder.document.get('Factions', []))


def _inventory_holder(npc: Record, npcs: dict[str, Record]) -> Record | None:
    return _holder(npc, npcs, INVENTORY)
