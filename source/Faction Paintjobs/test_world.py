from dataclasses import replace
from pathlib import Path

import pytest
from medit import JsonRecord

from world import (
    ADD,
    ADDON_INDEX,
    ARMA,
    ARMATURES,
    ARMO,
    ARMOR_ADDON,
    ATTACH_PARENT_SLOTS,
    ATTACH_POINT,
    COBJ,
    COLOR_REMAP,
    CREATED_OBJECT,
    DEFAULT,
    DEFAULT_OUTFIT,
    DEFAULT_TEMPLATE,
    ENTRIES,
    ENTRY,
    FACT,
    FACTION,
    FACTIONS,
    FACTIONS_TEMPLATE,
    FILTER_KEYWORD,
    FILTER_KEYWORDS,
    FLAGS,
    FUNCTION_TYPE,
    FURN,
    INCLUDED_MOD,
    INCLUDES,
    INVENTORY_TEMPLATE,
    ITEM,
    ITEMS,
    KEYWORDS,
    KYWD,
    LANGUAGE,
    LVLI,
    LVLN,
    MATERIAL_SWAPS,
    MODEL,
    MODEL_DATA,
    MODEL_FILE,
    MSWP,
    NOT_PLAYABLE_WEAPON,
    NPC,
    OBJECT_TEMPLATES,
    OMOD,
    ORIGINAL_MATERIAL,
    OTFT,
    PARENT_TEMPLATE,
    POWER_ARMOR,
    POWER_ARMOR_STAND,
    PROPERTIES,
    PROPERTY,
    RANK,
    RECORD,
    RECORD_FLAGS,
    REFERENCE,
    REMOVE,
    REPLACEMENT_MATERIAL,
    SUBSTITUTIONS,
    TARGET_KEYWORDS,
    TARGET_LANGUAGE,
    TEMPLATE,
    TEMPLATE_FLAGS,
    TRAIT_TEMPLATES,
    TRANSLATION,
    TRANSLATIONS,
    USES_FACTIONS,
    USES_INVENTORY,
    VALUE,
    WEAP,
    Config,
    Faction,
    Material,
    Record,
    Template,
    World,
    resolve,
)

BODY_SLOT_NAME = 'ap_gun_receiver'
COMBAT_ARMOR_BODY = 'DLC03\\armor\\CombatArmor\\Combat_Armor_Body.BGSM'
COMBAT_ARMOR_BODY_DATA = '0x04000000030000000000000001000000010000004C75AFEC64647300D34CE4639519A98F64647300D34CE4638BF07C6F64647300D34CE463EB271D8B6267736DB1546B7D'
LEVER = '0D1F8E:DLCCoast.esm'
LEVER_KEYWORD = '049CCB:DLCCoast.esm'
FINISH_SLOT = '000001:LeverActionWoodFinish.esp'
MAHOGANY = '000008:LeverActionWoodFinish.esp'
BIRCH = '00000F:LeverActionWoodFinish.esp'
BIRCH_SWAP = '000003:LeverActionWoodFinish.esp'
BODY_SLOT = '24A0D9:Fallout4.esm'
STOCK = 'DLC03\\Weapons\\4570LeverAction\\4570LeverActionStock.BGSM'
UPGRADE_SLOT_NAME = 'ap_lining'
UPGRADE_SLOT = '000002:LeverActionWoodFinish.esp'
TEST_CONFIG = Config(
    combat_stats=frozenset({'AttackDamage'}), body_slots=frozenset({BODY_SLOT_NAME}), upgrade_slots=frozenset({UPGRADE_SLOT_NAME}),
    default_words=frozenset(), epic=Faction('Epic', None, frozenset(), frozenset()), factions=())


def _omod(form_key: str, slot: str, properties: list[JsonRecord], **fields: object) -> Record:
    return Record(form_key, OMOD, form_key, {ATTACH_POINT: slot, TARGET_KEYWORDS: [LEVER_KEYWORD], PROPERTIES: properties, **fields})


def _swaps(record: str | None = None) -> JsonRecord:
    return {PROPERTY: MATERIAL_SWAPS, FUNCTION_TYPE: ADD, **({RECORD: record} if record else {})}


def _recipe(created: str) -> Record:
    return Record('R' + created, COBJ, '', {CREATED_OBJECT: created})


def _lever(**fields: object) -> Record:
    return Record(LEVER, WEAP, 'DLC03_LeverGun', {
        KEYWORDS: [LEVER_KEYWORD], ATTACH_PARENT_SLOTS: [FINISH_SLOT], MODEL: {MODEL_FILE: 'a.nif', MODEL_DATA: COMBAT_ARMOR_BODY_DATA}, **fields})


def _world(*records: Record, placed: frozenset[str] = frozenset({LEVER})) -> World:
    base = [
        Record(BODY_SLOT, KYWD, BODY_SLOT_NAME, {}), Record(UPGRADE_SLOT, KYWD, UPGRADE_SLOT_NAME, {}),
        Record(BIRCH_SWAP, MSWP, 'WoodFinishBirch', {SUBSTITUTIONS: [{ORIGINAL_MATERIAL: STOCK, REPLACEMENT_MATERIAL: 'Lever_Wood/Birch.BGSM'}]}),
        _omod(BIRCH, FINISH_SLOT, [_swaps(BIRCH_SWAP)]), _recipe(BIRCH)]
    return resolve(base + list(records), placed, ['Fallout4.esm', 'DLCCoast.esm', 'LeverActionWoodFinish.esp'], TEST_CONFIG)


def test_a_material_is_its_folder_and_name_ignoring_case_and_extension() -> None:
    assert Material.of_path(COMBAT_ARMOR_BODY) == Material.of_path('materials/dlc03/ARMOR/combatarmor/combat_armor_body.bgem')


def test_model_data_names_the_materials_an_author_swaps() -> None:
    world = _world(_lever())

    assert Material.of_path(COMBAT_ARMOR_BODY) in world.items[LEVER].materials


def test_a_crafted_omod_that_swaps_materials_is_a_paintjob() -> None:
    paintjob = _world().paintjobs[BIRCH]

    assert (paintjob.slot, [swap.replacement for swap in paintjob.swaps]) == (FINISH_SLOT, ['lever_wood\\birch.bgsm'])


def test_a_paintjobs_name_is_its_omods() -> None:
    world = _world(_omod('X', FINISH_SLOT, [_swaps(BIRCH_SWAP)], Name={VALUE: 'Birch'}), _recipe('X'))

    assert world.paintjobs['X'].name == 'Birch'


def test_a_localized_plugin_gives_a_paintjobs_name_in_its_target_language() -> None:
    name = {TARGET_LANGUAGE: 'English', TRANSLATIONS: [{LANGUAGE: 'German', TRANSLATION: 'Birke'}, {LANGUAGE: 'English', TRANSLATION: 'Birch'}]}
    world = _world(_omod('X', FINISH_SLOT, [_swaps(BIRCH_SWAP)], Name=name), _recipe('X'))

    assert world.paintjobs['X'].name == 'Birch'


def test_an_omod_no_recipe_makes_is_no_paintjob() -> None:
    assert 'X' not in _world(_omod('X', FINISH_SLOT, [_swaps(BIRCH_SWAP)])).paintjobs


def test_an_omod_that_changes_a_combat_stat_is_no_paintjob() -> None:
    world = _world(_omod('X', FINISH_SLOT, [_swaps(BIRCH_SWAP), {PROPERTY: 'AttackDamage', VALUE: 1.0}]), _recipe('X'))

    assert 'X' not in world.paintjobs


def test_an_omod_that_attaches_a_model_is_no_paintjob_though_it_swaps_materials() -> None:
    world = _world(_omod('X', FINISH_SLOT, [_swaps(BIRCH_SWAP)], Model={MODEL_FILE: 'receiver.nif'}), _recipe('X'))

    assert 'X' not in world.paintjobs


def test_an_omod_that_switches_the_items_model_is_no_paintjob() -> None:
    world = _world(_omod('X', FINISH_SLOT, [_swaps(BIRCH_SWAP), {PROPERTY: ADDON_INDEX, VALUE: 1}]), _recipe('X'))

    assert 'X' not in world.paintjobs


def test_an_omod_on_a_slot_that_holds_upgrades_is_no_paintjob() -> None:
    assert 'X' not in _world(_omod('X', UPGRADE_SLOT, [_swaps(BIRCH_SWAP)]), _recipe('X')).paintjobs


def test_a_swap_an_omod_removes_is_a_removal_not_a_swap_it_makes() -> None:
    removing = {PROPERTY: MATERIAL_SWAPS, FUNCTION_TYPE: REMOVE, RECORD: BIRCH_SWAP}
    world = _world(_omod('X', FINISH_SLOT, [removing, {PROPERTY: COLOR_REMAP, VALUE: 0.5}]), _recipe('X'))

    assert (world.paintjobs['X'].swaps, world.paintjobs['X'].removals) == (frozenset(), world.paintjobs[BIRCH].swaps)


def test_an_omod_that_swaps_nothing_is_its_slots_no_paint() -> None:
    world = _world(_omod(MAHOGANY, FINISH_SLOT, [_swaps()]), _recipe(MAHOGANY))

    assert world.paintjobs[MAHOGANY].is_no_paint


def test_an_omod_that_changes_nothing_on_a_slot_no_paintjob_uses_is_no_paintjob() -> None:
    assert 'X' not in _world(_omod('X', 'scope', []), _recipe('X')).paintjobs


def test_an_item_is_a_playable_untemplated_weapon_or_armor_that_the_game_places() -> None:
    world = _world(
        _lever(), Record('U', WEAP, '', {}), Record('T', WEAP, '', {TEMPLATE: LEVER}), Record('N', WEAP, '', {FLAGS: [NOT_PLAYABLE_WEAPON]}),
        Record('A', ARMO, '', {RECORD_FLAGS: 4}), placed=frozenset({LEVER, 'T', 'N', 'A'}))

    assert set(world.items) == {LEVER}


def test_an_items_slots_and_keywords_include_those_its_default_templates_omods_add() -> None:
    added = Record('M', OMOD, '', {ATTACH_PARENT_SLOTS: ['S'], PROPERTIES: [{PROPERTY: KEYWORDS, FUNCTION_TYPE: ADD, RECORD: 'K'}]})
    templates = [{INCLUDES: [{INCLUDED_MOD: 'Other'}]}, {DEFAULT: True, INCLUDES: [{INCLUDED_MOD: 'M'}]}]
    item = _world(added, _lever(ObjectTemplates=templates)).items[LEVER]

    assert ('S' in item.slots, 'K' in item.keywords) == (True, True)


def test_an_items_materials_include_its_armatures_and_the_parts_on_its_body_slots() -> None:
    material = Material.of_path(COMBAT_ARMOR_BODY)
    model = {MODEL_FILE: 'a.nif', MODEL_DATA: COMBAT_ARMOR_BODY_DATA}
    armor = Record('A', ARMO, '', {ARMATURES: [{ARMOR_ADDON: 'AA'}]})
    gun = _lever(Model={}, ObjectTemplates=[{INCLUDES: [{INCLUDED_MOD: 'P'}]}])
    world = _world(
        armor, gun, Record('AA', ARMA, '', {'WorldModel': {'Male': model}}), Record('P', OMOD, '', {ATTACH_POINT: BODY_SLOT, MODEL: model}),
        placed=frozenset({'A', LEVER}))

    assert (material in world.items['A'].materials, material in world.items[LEVER].materials) == (True, True)


def _list(form_key: str, *entries: str) -> Record:
    return Record(form_key, LVLI, form_key, {ENTRIES: [{ENTRY: {REFERENCE: entry}} for entry in entries]})


def test_a_leveled_list_spawns_the_items_of_the_lists_it_holds() -> None:
    world = _world(_lever(), _list('Outer', 'Inner', 'Ammo'), _list('Inner', LEVER), _list('Chems', 'Stimpak'))

    assert {key: leveled_list.items for key, leveled_list in world.lists.items()} == {'Outer': {LEVER}, 'Inner': {LEVER}}


def test_a_leveled_list_holds_the_lists_that_spawn_an_item_and_names_its_filter_keywords() -> None:
    inner = Record('Inner', LVLI, 'Inner', {ENTRIES: [{ENTRY: {REFERENCE: LEVER}}], FILTER_KEYWORDS: [{FILTER_KEYWORD: 'KR'}]})
    world = _world(_lever(), Record('KR', KYWD, 'if_tmp_armor_Heavy', {}), _list('Outer', 'Inner', 'Chems'), inner, _list('Chems', 'Stimpak'))

    assert (world.lists['Outer'].held, world.lists['Inner'].keywords) == ({'Inner'}, {'if_tmp_armor_Heavy'})


def _npc(form_key: str, body: JsonRecord) -> Record:
    return Record(form_key, NPC, form_key, body)


def test_an_npcs_game_factions_are_its_own_else_its_templates_and_a_leveled_npcs_are_its_npcs() -> None:
    world = _world(
        Record('RF', FACT, 'RaiderFaction', {}), Record('GF', FACT, 'GunnerFaction', {}), Record('TF', FACT, 'TrapperFaction', {}),
        _npc('Raider', {FACTIONS: [{FACTION: 'RF'}, {FACTION: 'GF', RANK: -1}]}), _npc('Gunner', {FACTIONS: [{FACTION: 'GF'}]}),
        Record('Leveled', LVLN, 'Leveled', {ENTRIES: [{ENTRY: {REFERENCE: 'Raider'}}, {ENTRY: {REFERENCE: 'Gunner'}}]}),
        _npc('ByTrait', {TEMPLATE_FLAGS: 'Factions', TRAIT_TEMPLATES: {FACTIONS_TEMPLATE: 'Leveled'}, FACTIONS: [{FACTION: 'TF'}]}),
        _npc('ByDefault', {TEMPLATE_FLAGS: str(USES_FACTIONS | USES_INVENTORY), DEFAULT_TEMPLATE: 'Raider'}))

    assert world.npc_factions == {
        'Raider': {'RaiderFaction'}, 'Gunner': {'GunnerFaction'}, 'ByTrait': {'RaiderFaction', 'GunnerFaction'}, 'ByDefault': {'RaiderFaction'}}


def test_an_npcs_gear_comes_through_its_items_outfit_and_power_armor_furniture_else_its_inventory_template() -> None:
    world = _world(
        _npc('Raider', {ITEMS: [{ITEM: {ITEM: 'Guns', 'Count': 1}}], DEFAULT_OUTFIT: 'Outfit'}),
        _npc('Templated', {
            TEMPLATE_FLAGS: 'Inventory', TRAIT_TEMPLATES: {INVENTORY_TEMPLATE: 'Leveled'}, ITEMS: [{ITEM: {ITEM: 'Guns'}}],
            POWER_ARMOR_STAND: 'Stand'}),
        Record('Outfit', OTFT, 'Outfit', {ITEMS: ['Armor']}), Record('Leveled', LVLN, 'Leveled', {ENTRIES: [{ENTRY: {REFERENCE: 'Raider'}}]}),
        Record('Stand', FURN, 'Stand', {ITEMS: [{ITEM: {ITEM: 'Core', 'Count': 1}}, {ITEM: {ITEM: 'Set', 'Count': 1}}]}))

    assert world.gear == {
        'Raider': {'Guns', 'Outfit'}, 'Templated': {'Leveled', 'Stand'}, 'Outfit': {'Armor'}, 'Leveled': {'Raider'}, 'Stand': {'Core', 'Set'}}


def test_an_item_with_the_power_armor_keyword_is_power_armor() -> None:
    world = _world(Record('KP', KYWD, POWER_ARMOR, {}), Record('T', ARMO, '', {KEYWORDS: ['KP']}), _lever(), placed=frozenset({'T', LEVER}))

    assert (world.items['T'].is_power_armor, world.items[LEVER].is_power_armor) == (True, False)


def test_a_list_spawns_each_item_with_the_filter_keywords_of_the_lists_on_each_of_its_ways() -> None:
    lining_a = Record('A', LVLI, 'A', {ENTRIES: [{ENTRY: {REFERENCE: LEVER}}], FILTER_KEYWORDS: [{FILTER_KEYWORD: 'KA'}]})
    lining_b = Record('B', LVLI, 'B', {ENTRIES: [{ENTRY: {REFERENCE: LEVER}}], FILTER_KEYWORDS: [{FILTER_KEYWORD: 'KB'}]})
    outer = Record('Set', LVLI, 'Set', {ENTRIES: [{ENTRY: {REFERENCE: 'A'}}, {ENTRY: {REFERENCE: 'B'}}], FILTER_KEYWORDS: [{FILTER_KEYWORD: 'KS'}]})

    assert _world(_lever(), lining_a, lining_b, outer).spawned_with('Set') == {LEVER: {'KA', 'KB', 'KS'}}


def test_an_item_has_its_object_templates_and_one_without_has_an_empty_default_one() -> None:
    templates = [{KEYWORDS: ['KA'], INCLUDES: [{INCLUDED_MOD: BIRCH}]}, {PARENT_TEMPLATE: 0}]
    world = _world(_lever(**{OBJECT_TEMPLATES: templates}), Record('T', ARMO, '', {}), placed=frozenset({'T', LEVER}))

    assert (world.items[LEVER].templates, world.items['T'].templates) == (
        (Template(frozenset({'KA'}), frozenset({BIRCH})), Template(parent=0)), (Template(),))


def test_a_suit_is_the_power_armor_its_furnitures_lists_spawn_with_the_filter_keywords_on_their_way() -> None:
    world = _world(
        Record('KP', KYWD, POWER_ARMOR, {}), Record('T', ARMO, '', {KEYWORDS: ['KP']}), _lever(),
        Record('Set', LVLI, 'Set', {ENTRIES: [{ENTRY: {REFERENCE: 'T'}}, {ENTRY: {REFERENCE: LEVER}}], FILTER_KEYWORDS: [{FILTER_KEYWORD: 'KS'}]}),
        Record('Stand', FURN, 'Stand', {ITEMS: [{ITEM: {ITEM: 'Core', 'Count': 1}}, {ITEM: {ITEM: 'Set', 'Count': 1}}]}),
        placed=frozenset({'T', LEVER}))

    assert world.suit('Stand') == {'T': {'KS'}}


def test_a_configured_game_faction_the_load_order_lacks_is_refused() -> None:
    config = replace(TEST_CONFIG, factions=(Faction('Raiders', None, frozenset(), frozenset(), frozenset({'RaiderFaction'})),))

    with pytest.raises(ValueError, match='RaiderFaction'):
        resolve([], frozenset(), [], config)


def test_the_configuration_gives_the_factions_in_order_each_with_its_keyword_if_it_names_one_and_its_game_factions(tmp_path: Path) -> None:
    path = tmp_path / 'config.toml'
    path.write_text(
        'combat_stats = []\nbody_slots = []\nupgrade_slots = []\ndefault_words = []\n'
        '[epic]\nkeyword = "if_Epic_Restricted"\nlists = ["CustomItem"]\npaintjobs = ["Gold"]\n'
        '[[factions]]\nname = "Raiders"\ngame_factions = ["RaiderFaction"]\nlists = ["Raider"]\npaintjobs = ["Red"]\n'
        '[[factions]]\nname = "Operators"\nkeyword = "DLC04_if_tmp_Operators_Restricted"\nlists = []\npaintjobs = []\n')
    config = Config.load(path)

    assert (config.epic, [(faction.name, faction.keyword, faction.game_factions) for faction in config.factions]) == (
        Faction('Epic', 'if_Epic_Restricted', frozenset({'CustomItem'}), frozenset({'Gold'})),
        [('Raiders', None, {'RaiderFaction'}), ('Operators', 'DLC04_if_tmp_Operators_Restricted', frozenset())])
