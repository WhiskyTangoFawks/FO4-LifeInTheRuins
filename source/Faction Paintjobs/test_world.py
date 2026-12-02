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
    FLAGS,
    FUNCTION_TYPE,
    INCLUDED_MOD,
    INCLUDES,
    KEYWORDS,
    KYWD,
    MATERIAL_SWAPS,
    MODEL,
    MODEL_DATA,
    MODEL_FILE,
    MSWP,
    NOT_PLAYABLE_WEAPON,
    OMOD,
    ORIGINAL_MATERIAL,
    PROPERTIES,
    PROPERTY,
    RECORD,
    RECORD_FLAGS,
    REMOVE,
    REPLACEMENT_MATERIAL,
    SUBSTITUTIONS,
    TARGET_KEYWORDS,
    TEMPLATE,
    VALUE,
    WEAP,
    Config,
    Material,
    Record,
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
    default_words=frozenset())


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


def test_a_swap_an_omod_removes_is_no_swap_it_makes() -> None:
    removing = {PROPERTY: MATERIAL_SWAPS, FUNCTION_TYPE: REMOVE, RECORD: BIRCH_SWAP}
    world = _world(_omod('X', FINISH_SLOT, [removing, {PROPERTY: COLOR_REMAP, VALUE: 0.5}]), _recipe('X'))

    assert world.paintjobs['X'].swaps == frozenset()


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
