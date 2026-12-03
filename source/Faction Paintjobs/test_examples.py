"""The examples in spec/algorithm.md, on the live load order. They need Modbench serving."""
import json
from collections import Counter
from collections.abc import Iterator
from dataclasses import replace
from typing import NamedTuple

import medit
import pytest
from medit import JsonRecord

from claims import Claims, claim
from patch import (
    EDITOR_ID,
    FORM_KEY,
    LOOSE_MOD,
    PARENT_TEMPLATE,
    USES_SKILL,
    records,
)
from table import Table, effect, fits_by_author, table, with_no_paints
from world import (
    ARMO,
    ATTACH_POINT,
    COLOR_REMAP,
    CONFIG,
    EDITOR_ID_PREFIX,
    ENTRIES,
    ENTRY,
    FILTER_KEYWORD,
    FILTER_KEYWORDS,
    FUNCTION_TYPE,
    FURN,
    INCLUDED_MOD,
    INCLUDES,
    INVENTORY_TEMPLATE,
    ITEM,
    ITEMS,
    KEYWORDS,
    KYWD,
    LVLI,
    LVLN,
    MATERIAL_SWAPS,
    NPC,
    OBJECT_TEMPLATES,
    OMOD,
    ORIGINAL_MATERIAL,
    OTFT,
    PROPERTIES,
    PROPERTY,
    RECORD,
    REFERENCE,
    REMOVE,
    REPLACEMENT_MATERIAL,
    SUBSTITUTIONS,
    TARGET_KEYWORDS,
    TRAIT_TEMPLATES,
    WEAP,
    Config,
    Item,
    Material,
    Paintjob,
    Record,
    World,
    gear_of,
    read,
)

ART_OF_WAR = 'ArtOfWar.esp'
GUNMETAL = 'GunmetalWeaponSkins.esp'


class Given(NamedTuple):
    editor_id: str
    plugin: str
    by_author: bool


@pytest.fixture(scope='module')
def config() -> Config:
    return Config.load(CONFIG)


@pytest.fixture(scope='module')
def world(config: Config) -> World:
    return with_no_paints(read(config))


@pytest.fixture(scope='module')
def chosen(world: World) -> Table:
    return table(world)


@pytest.fixture(scope='module')
def claims(world: World, chosen: Table, config: Config) -> Claims:
    return claim(world, chosen, config)


@pytest.fixture(scope='module')
def written(world: World, chosen: Table, claims: Claims) -> list[JsonRecord | medit.NewRecord]:
    return records(world, chosen, claims)


def _item(world: World, editor_id: str) -> Item:
    [item] = [item for item in world.items.values() if item.editor_id == editor_id]
    return item


def _paintjob(world: World, editor_id: str) -> Paintjob:
    [paintjob] = [paintjob for paintjob in world.paintjobs.values() if paintjob.editor_id == editor_id]
    return paintjob


def _given(world: World, chosen: Table, editor_id: str) -> list[Given]:
    item = _item(world, editor_id)
    paintjobs = [world.paintjobs[key] for key in chosen.get(item.form_key, frozenset())]
    return [Given(paintjob.editor_id, paintjob.form_key.partition(':')[2], fits_by_author(paintjob, item)) for paintjob in paintjobs]


def test_laser_musket(world: World, chosen: Table) -> None:
    given = _given(world, chosen, 'LaserMusket')

    assert Counter((paintjob.plugin, paintjob.by_author) for paintjob in given) == {
        (ART_OF_WAR, True): 22, (ART_OF_WAR, False): 8, ('ccBGSFO4110-WS_Enclave.esl', True): 1, ('Fallout4.esm', True): 1,
        ('AmericaRising2.esm', False): 1}
    assert {'ccBGSFO4110_mod_Material_Paint_Enclave', 'AR_mod_paintjob_LaserGun_Enclave'} <= {paintjob.editor_id for paintjob in given}
    assert _paintjob(world, 'Weapon_Material_Default').is_no_paint


def test_lever_action_rifle(world: World, chosen: Table) -> None:
    given = _given(world, chosen, 'DLC03_LeverGun')

    assert (len(given), {paintjob.plugin for paintjob in given}, all(paintjob.by_author for paintjob in given)) == (
        6, {'LeverActionWoodFinish.esp'}, True)
    assert _paintjob(world, 'WoodFinish_mod_LeverGun_Finish_Mahogany').is_no_paint


@pytest.mark.parametrize('editor_id', ['PipeGun', 'PipeBoltAction'])
def test_pipe_guns_take_gunmetals_wood_and_metal_slots_each_with_a_no_paint(world: World, chosen: Table, editor_id: str) -> None:
    given = [world.paintjobs[key] for key in chosen[_item(world, editor_id).form_key]]
    slot_names = {world.records[paintjob.slot].editor_id for paintjob in given if paintjob.form_key.endswith(GUNMETAL)}
    no_paints = Counter(world.records[paintjob.slot].editor_id for paintjob in given if paintjob.is_no_paint)

    assert (slot_names, no_paints) == ({'HARVEST_ap_WoodMaterial', 'ap_WeaponMaterial'}, {'HARVEST_ap_WoodMaterial': 1, 'ap_WeaponMaterial': 1})


def test_police_glasses_keep_one_of_clothing_color_varietys_two_slots_and_get_a_made_no_paint(
        world: World, chosen: Table, written: list[JsonRecord | medit.NewRecord]) -> None:
    glasses = _item(world, 'ClothesPoliceGlasses')
    [slot] = {world.paintjobs[key].slot for key in chosen[glasses.form_key]}
    [no_paint] = [
        record.document for record in written
        if isinstance(record, medit.NewRecord) and record.record_type == OMOD and record.document[ATTACH_POINT] == slot
        and INCLUDES not in record.document]
    [override] = [record for record in written if isinstance(record, dict) and record.get(FORM_KEY) == glasses.form_key]

    assert set(no_paint[TARGET_KEYWORDS]) <= set(override[KEYWORDS])


def test_combat_rifle(world: World, chosen: Table) -> None:
    tenmm = {key for key in world.paintjobs if key.endswith(GUNMETAL) and '10mm' in world.paintjobs[key].editor_id}

    assert tenmm
    assert not tenmm & chosen[_item(world, 'CombatRifle').form_key]


def test_hunting_rifle_offers_one_of_two_designs_that_swap_the_same(world: World, chosen: Table) -> None:
    given = {paintjob.editor_id for paintjob in _given(world, chosen, 'HuntingRifle')}

    assert len(given & {'Del20_mod_Material_BAR', 'Del20_mod_Material_Bravo'}) == 1


def test_hunting_rifle_drops_a_paintjob_another_does_more_than(world: World, chosen: Table) -> None:
    rifle = _item(world, 'HuntingRifle')
    og = _paintjob(world, 'GUNMETAL_mod_CombatGun_Material_OG')

    assert og.form_key not in chosen[rifle.form_key]
    assert any(
        effect(world.paintjobs[key], rifle).replacements > effect(og, rifle).replacements and world.paintjobs[key].slot == og.slot
        for key in chosen[rifle.form_key])


def test_marine_armor_left_arm(world: World, chosen: Table) -> None:
    marine = _item(world, 'DLC03_Armor_Marine_ArmLeft')
    painting = [world.paintjobs[key] for key in chosen[marine.form_key] if not world.paintjobs[key].is_no_paint]

    assert Counter(paintjob.form_key.partition(':')[2] for paintjob in painting) == {'CCV-MarineCombatArmor.esp': 20}


def test_gamma_laser(world: World, chosen: Table) -> None:
    laser = _item(world, '0H_GammaLaser')
    by_author = [paintjob for paintjob in world.paintjobs.values() if fits_by_author(paintjob, laser)]

    assert (laser.materials, len(chosen[laser.form_key]), len(by_author)) == (frozenset(), 24, 24)


def test_t60_torso_gets_each_dc_guard_design_once(world: World, chosen: Table) -> None:
    torso = _item(world, 'Armor_Power_T60_Torso')
    designs = Counter(
        world.paintjobs[key].editor_id.rsplit('_', 1)[1] for key in chosen[torso.form_key] if key.endswith('DCGuard_Overhaul.esp'))

    assert designs and set(designs.values()) == {1}


def test_the_patch_makes_no_weapon_or_armor_record(written: list[JsonRecord | medit.NewRecord]) -> None:
    assert [record.document[FORM_KEY] for record in written if isinstance(record, medit.NewRecord) and record.record_type in {WEAP, ARMO}] == []


def test_the_handmade_guns_operators_template_takes_the_operators_paintjobs_and_gets_no_copy(
        world: World, written: list[JsonRecord | medit.NewRecord]) -> None:
    gun = _item(world, 'DLC04_HandMadeGun')
    [operators] = [record.form_key for record in world.records.values() if record.editor_id == 'DLC04_if_tmp_Operators_Restricted']
    [override] = [record for record in written if isinstance(record, dict) and record.get(FORM_KEY) == gun.form_key]
    tagged = [template for template in override[OBJECT_TEMPLATES] if operators in template.get(KEYWORDS, [])]
    [collection] = [
        record.document for record in written if isinstance(record, medit.NewRecord)
        and record.document[FORM_KEY] in {include[INCLUDED_MOD] for include in tagged[0][INCLUDES]}
        and record.document[EDITOR_ID].startswith('FPJ_Operators_')]

    assert (len(tagged), PARENT_TEMPLATE in tagged[0]) == (1, False)
    assert 'Operators Colors' in {world.paintjobs[include[INCLUDED_MOD]].name for include in collection[INCLUDES]}


def test_each_child_template_the_patch_gives_power_armor_carries_a_suit_keyword(
        world: World, written: list[JsonRecord | medit.NewRecord]) -> None:
    suit_keywords = {
        record.document[FORM_KEY] for record in written
        if isinstance(record, medit.NewRecord) and record.record_type == KYWD and record.document[EDITOR_ID].startswith('FPJ_if_tmp_PA_')}
    added = [
        template for record in written if isinstance(record, dict) and (item := world.items.get(record.get(FORM_KEY, ''))) and item.is_power_armor
        for template in record[OBJECT_TEMPLATES][len(item.templates):]]

    assert suit_keywords
    assert added
    assert [template for template in added if not set(template[KEYWORDS]) <= suit_keywords] == []


def test_clints_stand_names_one_list_of_its_suit_in_place_of_its_five_piece_lists_and_each_wears_one_suit_keyword(
        world: World, written: list[JsonRecord | medit.NewRecord]) -> None:
    [stand] = [record for record in world.records.values() if record.editor_id == 'DN109_PowerArmorClint']
    [override] = [record for record in written if isinstance(record, dict) and record.get(FORM_KEY) == stand.form_key]
    made = {record.document[FORM_KEY]: record.document for record in written if isinstance(record, medit.NewRecord)}
    pieces = [entry[ITEM][ITEM] for entry in stand.body[ITEMS] if entry[ITEM][ITEM] in world.lists]
    [suit] = [entry[ITEM][ITEM] for entry in override[ITEMS] if entry[ITEM][ITEM] in made]
    is_copy = FILTER_KEYWORDS in made[suit]
    copies = [made[suit]] if is_copy else [made[entry[ENTRY][REFERENCE]] for entry in made[suit][ENTRIES]]

    assert len(pieces) == 5
    assert [entry[ITEM][ITEM] for entry in override[ITEMS] if entry[ITEM][ITEM] in world.lists] == []
    assert all({entry[ENTRY][REFERENCE] for entry in copy[ENTRIES]} == set(pieces) and len(copy[FILTER_KEYWORDS]) == 1 for copy in copies)


class Look(NamedTuple):
    """How a paintjob leaves an item: each material it replaces, each swap it removes, its other properties, and the slot it clears when it
    changes nothing."""
    replaced: frozenset[tuple[Material, str, float | None]]
    removed: frozenset[tuple[Material, str, float | None]]
    others: frozenset[str]
    clears: str | None


def _look(world: World, item: Item, form_key: str) -> Look:
    record = world.records.get(form_key)
    properties = record.body.get(PROPERTIES, []) if record else []

    def substituted(removing: bool) -> frozenset[tuple[Material, str, float | None]]:
        swap_keys = [prop.get(RECORD) for prop in properties if prop.get(PROPERTY) == MATERIAL_SWAPS and (prop.get(FUNCTION_TYPE) == REMOVE) is removing]
        substitutions = [
            substitution for key in swap_keys if key in world.records for substitution in world.records[key].body.get(SUBSTITUTIONS, [])]
        swaps = {
            (Material.of_path(original), substitution.get(REPLACEMENT_MATERIAL, '').lower().replace('/', '\\'), substitution.get(COLOR_REMAP))
            for substitution in substitutions if (original := substitution.get(ORIGINAL_MATERIAL))}
        return frozenset(swap for swap in swaps if not item.materials or swap[0] in item.materials)

    replaced, removed = substituted(removing=False), substituted(removing=True)
    others = frozenset(json.dumps(prop, sort_keys=True) for prop in properties if prop.get(PROPERTY) != MATERIAL_SWAPS)
    return Look(replaced, removed, others, None if replaced or removed or others else world.paintjobs[form_key].slot)


def test_no_paintjob_keeps_its_loose_mod(world: World, written: list[JsonRecord | medit.NewRecord]) -> None:
    overrides = {record[FORM_KEY]: record for record in written if isinstance(record, dict) and FORM_KEY in record}
    loose = [key for key in world.paintjobs if key in world.records and LOOSE_MOD in world.records[key].body]

    assert loose
    assert [world.paintjobs[key].editor_id for key in loose if LOOSE_MOD in overrides.get(key, world.records[key].body)] == []


def test_no_item_gets_two_paintjobs_that_leave_it_looking_the_same(world: World, chosen: Table) -> None:
    repeated = {
        world.items[item].editor_id: count for item, paintjobs in chosen.items()
        if (count := len(paintjobs) - len({_look(world, world.items[item], key) for key in paintjobs}))}

    assert repeated == {}


def test_a_disciple_in_raider_gear_takes_it_through_a_copy_carrying_the_disciples_keyword_whose_items_take_disciples_paintjobs(
        world: World, written: list[JsonRecord | medit.NewRecord]) -> None:
    made = {record.document[EDITOR_ID]: record.document for record in written if isinstance(record, medit.NewRecord)}
    overrides = {world.records[record[FORM_KEY]].editor_id: record for record in written if isinstance(record, dict)}
    template, copy = made['FPJ_Disciples_EncRaider01Template'], made['FPJ_Disciples_LLI_Raider_Weapons']
    [keyword] = [key for key, record in world.records.items() if record.editor_id == 'DLC04_if_tmp_Disciples_Restricted']

    assert (
        overrides['DLC04_EncRaider07Disciple'][TRAIT_TEMPLATES][INVENTORY_TEMPLATE], copy[FORM_KEY] in {entry[ITEM][ITEM] for entry in template[ITEMS]},
        keyword in {chance[FILTER_KEYWORD] for chance in copy[FILTER_KEYWORDS]},
        any(keyword in each.get(KEYWORDS, []) for each in overrides['Spadey_Weap_PipeCarbine'][OBJECT_TEMPLATES]),
    ) == (template[FORM_KEY], True, True, True)


def test_no_list_spawns_an_item_through_two_factions_keywords(
        world: World, config: Config, written: list[JsonRecord | medit.NewRecord]) -> None:
    lists = {key: record.body for key, record in world.records.items() if record.record_type == LVLI}
    lists |= {record[FORM_KEY]: record for record in written if isinstance(record, dict) and record.get(FORM_KEY) in lists}
    lists |= {record.document[FORM_KEY]: record.document for record in written if isinstance(record, medit.NewRecord) and record.record_type == LVLI}
    editor_ids = {key: record.editor_id for key, record in world.records.items()} | {
        record.document[FORM_KEY]: record.document[EDITOR_ID] for record in written if isinstance(record, medit.NewRecord)}
    faction_keywords = {faction.keyword or f'{EDITOR_ID_PREFIX}if_tmp_{faction.name}_Restricted' for faction in config.factions}
    found: dict[str, set[frozenset[str]]] = {}

    def paths(key: str, above: frozenset[str]) -> set[frozenset[str]]:
        """The faction keywords on each path from the list to an item."""
        if key not in found and key not in above:
            here = frozenset(editor_ids[chance[FILTER_KEYWORD]] for chance in lists[key].get(FILTER_KEYWORDS, [])) & faction_keywords
            inner = [entry.get(ENTRY, {}).get(REFERENCE, '') for entry in lists[key].get(ENTRIES, [])]
            found[key] = {here | below for held in inner if held in lists for below in paths(held, above | {key})} | {here}
        return found.get(key, set())

    assert faction_keywords <= set(editor_ids.values())
    assert {editor_ids[key] for key in lists for path in paths(key, frozenset()) if len(path) > 1} == set()


def test_no_factions_npc_takes_gear_through_another_factions_keyword(
        world: World, config: Config, written: list[JsonRecord | medit.NewRecord]) -> None:
    records = dict(world.records)
    records |= {record[FORM_KEY]: replace(records[record[FORM_KEY]], body=record) for record in written if isinstance(record, dict) and record.get(FORM_KEY) in records}
    records |= {
        record.document[FORM_KEY]: Record(record.document[FORM_KEY], record.record_type, record.document[EDITOR_ID], record.document)
        for record in written if isinstance(record, medit.NewRecord)}
    keyword_of = {faction.name: faction.keyword or f'{EDITOR_ID_PREFIX}if_tmp_{faction.name}_Restricted' for faction in config.factions}
    reached: dict[str, frozenset[str]] = {}

    def keywords(key: str) -> frozenset[str]:
        """The EditorIDs of the filter keywords on the way from the record to the items it gives."""
        record = records.get(key)
        if key in reached or record is None or record.record_type not in {LVLI, NPC, OTFT, LVLN, FURN}:
            return reached.get(key, frozenset())
        reached[key] = frozenset()
        if record.record_type == LVLI:
            here = frozenset(records[chance[FILTER_KEYWORD]].editor_id for chance in record.body.get(FILTER_KEYWORDS, []) if chance.get(FILTER_KEYWORD) in records)
            named = [entry.get(ENTRY, {}).get(REFERENCE, '') for entry in record.body.get(ENTRIES, [])]
        else:
            here, named = frozenset(), list(gear_of(record))
        reached[key] = here.union(*(keywords(inner) for inner in named))
        return reached[key]

    # Nuka-World's gang templates take raiders' factions, but only the gangs' NPCs, which have their own, take their inventory.
    templates = frozenset().union(*(gear for key, gear in world.gear.items() if world.records[key].record_type == NPC))
    taking = {
        world.records[npc].editor_id: sorted(rivals)
        for npc, game_factions in world.npc_factions.items() if world.records[npc].record_type == NPC and npc not in templates
        and (faction := next((each for each in config.factions if each.game_factions & game_factions), None))
        and (rivals := keywords(npc) & {keyword for name, keyword in keyword_of.items() if name != faction.name})}

    assert taking == {}


def _differences(winning: object, patched: object) -> Iterator[object]:
    """The values the patched copy has in place of the winning copy's."""
    if isinstance(patched, dict):
        winning = winning if isinstance(winning, dict) else {}
        for field in winning.keys() | patched.keys():
            yield from _differences(winning.get(field), patched.get(field))
    elif isinstance(winning, list) and isinstance(patched, list) and len(winning) == len(patched):
        for was, now in zip(winning, patched, strict=True):
            yield from _differences(was, now)
    elif winning != patched:
        yield patched


def test_each_npc_outfit_leveled_npc_and_furniture_the_patch_overrides_or_copies_is_the_winning_copy_but_for_the_patchs_records_it_names(
        world: World, written: list[JsonRecord | medit.NewRecord], config: Config) -> None:
    gear = {NPC, OTFT, LVLN, FURN}
    made = {record.document[FORM_KEY] for record in written if isinstance(record, medit.NewRecord)}
    copied_from = {
        f'{EDITOR_ID_PREFIX}{faction.name}_{record.editor_id}': key
        for faction in config.factions for key, record in world.records.items() if record.record_type in gear}
    overrides = [(record[FORM_KEY], record) for record in written if isinstance(record, dict) and world.records[record[FORM_KEY]].record_type in gear]
    copies = [
        (copied_from[record.document[EDITOR_ID]], record.document) for record in written
        if isinstance(record, medit.NewRecord) and record.record_type in gear]

    def kept(original: str, body: JsonRecord) -> JsonRecord:
        """The body but its EditorID, and a furniture's items but its suit's lists and the list they give way to, and no skill, which the
        record index misreads."""
        body = {field: value for field, value in body.items() if field != EDITOR_ID}
        if world.records[original].record_type != FURN:
            return body
        items = [entry for entry in body.get(ITEMS, []) if entry[ITEM][ITEM] not in world.lists.keys() | made]
        return {**{field: value for field, value in body.items() if field != USES_SKILL}, ITEMS: items}

    assert overrides
    assert copies
    assert [
        original for original, record in overrides + copies
        if any(not (isinstance(value, str) and value in made) for value in _differences(kept(original, world.records[original].body), kept(original, record)))] == []