from dataclasses import replace

import medit
import pytest
from medit import JsonRecord

from claims import Claim, Claims
from patch import (
    ALWAYS,
    BENCH_TYPE_ONLY,
    CHANCE,
    CONDITIONS,
    COUNT,
    EDITOR_ID,
    FILTER_KEYWORD,
    FILTER_KEYWORDS,
    FORM_KEY,
    LEVEL,
    LOOSE_MOD,
    NEVER,
    PARENT_TEMPLATE,
    PICKS_ANY_LEVEL,
    RESTRICTED,
    TEMPLATE_PICKS_ONE,
    USE_ALL,
    USES_SKILL,
    WBDT_STATE,
    groups,
    records,
    report,
)
from world import (
    ATTACH_PARENT_SLOTS,
    ATTACH_POINT,
    COBJ,
    CREATED_OBJECT,
    DEFAULT,
    DEFAULT_OUTFIT,
    DEFAULT_TEMPLATE,
    ENTRIES,
    ENTRY,
    FLAGS,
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
    NPC,
    OBJECT_TEMPLATES,
    OBJECT_TYPE,
    OMOD,
    OTFT,
    POWER_ARMOR_STAND,
    RECORD_FLAGS,
    REFERENCE,
    TARGET_KEYWORDS,
    TEMPLATE_FLAGS,
    TRAIT_TEMPLATES,
    WEAP,
    Faction,
    Item,
    LeveledList,
    Paintjob,
    Record,
    World,
    object_templates,
    patch_form_key,
)

SLOT = 'paint'
A, B, C = '000A01:Paint.esp', '000A02:Paint.esp', '000A03:Paint.esp'
MADE = '000A04:Faction Paintjobs.esp'
AUTHOR_KEYWORD = 'K'
TABLE = {'X': frozenset({A, B, MADE}), 'Y': frozenset({A, MADE})}
DEFAULTS = frozenset({A, MADE})
CLAIMS = Claims(DEFAULTS, ())
OTHER_SLOT_OMOD = 'O'
OPERATORS_KEYWORD = 'OK'
RAIDER_LIST, TAGGED_LIST = 'L1', 'L2'
RAIDER_KEYWORD = patch_form_key('FPJ_if_tmp_Raiders_Restricted')
RAIDERS = Claim(
    Faction('Raiders', None, frozenset(), frozenset()), frozenset({B}), frozenset({RAIDER_LIST, TAGGED_LIST}), frozenset({'X', 'Y'}))
OPERATORS = Claim(
    Faction('Operators', 'DLC04_if_tmp_Operators_Restricted', frozenset(), frozenset()), frozenset({B}), frozenset(), frozenset({'X', 'Y'}))


def _paintjob(form_key: str, rank: int, editor_id: str, remap: frozenset[float]) -> Paintjob:
    return Paintjob(form_key, editor_id, editor_id, SLOT, frozenset({AUTHOR_KEYWORD}), frozenset(), remap, frozenset(), rank)


def _world(editor_ids: tuple[str, str, str] = ('mod_A', 'mod_B', 'mod_C'), templates: list[JsonRecord] | None = None) -> World:
    """Three paintjobs from the load order, and a "no paint" made for their slot."""
    paintjobs = {key: _paintjob(key, rank, editor_id, frozenset({0.5})) for rank, (key, editor_id) in enumerate(zip((A, B, C), editor_ids, strict=True))}
    paintjobs[MADE] = _paintjob(MADE, 3, 'FPJ_NoPaint', frozenset())
    held = {OBJECT_TEMPLATES: templates} if templates else {}
    items = {key: Item(key, key, frozenset(), frozenset(), frozenset(), templates=object_templates(held)) for key in ('X', 'Y')}
    bodies = [
        Record(key, OMOD, '', {OBJECT_TYPE: 'ArmorModification', ATTACH_POINT: SLOT, TARGET_KEYWORDS: [AUTHOR_KEYWORD], LOOSE_MOD: 'L'})
        for key in (A, B, C)]
    bodies += [Record(key, WEAP, '', {FORM_KEY: key, KEYWORDS: [AUTHOR_KEYWORD], **held}) for key in items]
    bodies += [
        Record('RC', COBJ, '', {CREATED_OBJECT: C}), Record(SLOT, KYWD, 'ap_paint', {}),
        Record(OTHER_SLOT_OMOD, OMOD, '', {ATTACH_POINT: 'scope'}),
        Record(OPERATORS_KEYWORD, KYWD, 'DLC04_if_tmp_Operators_Restricted', {RECORD_FLAGS: RESTRICTED}), Record(RAIDER_LIST, LVLI, 'LL_Raider', {FORM_KEY: RAIDER_LIST}),
        Record(TAGGED_LIST, LVLI, 'LL_Raider_Tagged', {FORM_KEY: TAGGED_LIST, FILTER_KEYWORDS: [{FILTER_KEYWORD: RAIDER_KEYWORD}]})]
    return World(paintjobs, items, {A: (), B: (), C: ('RC',), MADE: ()}, {record.form_key: record for record in bodies})


def _written(world: World, field: str, claims: Claims = CLAIMS) -> list[JsonRecord]:
    return [record for record in records(world, TABLE, claims) if isinstance(record, dict) and field in record]


def _made(world: World, record_type: str, claims: Claims = CLAIMS) -> list[JsonRecord]:
    return [
        record.document for record in records(world, TABLE, claims)
        if isinstance(record, medit.NewRecord) and record.record_type == record_type]


def _collections(world: World, claims: Claims = CLAIMS) -> list[JsonRecord]:
    return [omod for omod in _made(world, OMOD, claims) if INCLUDES in omod]


def _templates(world: World, item: str, claims: Claims = CLAIMS) -> list[JsonRecord]:
    [body] = [body for body in _written(world, KEYWORDS, claims) if body[FORM_KEY] == item]
    return body[OBJECT_TEMPLATES]


def _collection_of(world: World, claims: Claims, editor_id_start: str) -> str:
    [collection] = [omod[FORM_KEY] for omod in _collections(world, claims) if omod[EDITOR_ID].startswith(editor_id_start)]
    return collection


def test_paintjobs_that_go_to_the_same_items_share_one_keyword_named_for_the_earliest() -> None:
    made = groups(_world().paintjobs, {'X': frozenset({A, B}), 'Y': frozenset({A, B})})

    assert [(group.editor_id, group.paintjobs) for group in made] == [('FPJ_mod_A_000A01', (A, B))]


def test_paintjobs_that_share_an_editor_id_get_keywords_of_their_own() -> None:
    made = groups(_world(('mod_Black', 'mod_Black', 'mod_C')).paintjobs, TABLE)

    assert len({group.keyword for group in made}) == 2


def test_each_paintjob_has_no_loose_mod_and_each_an_item_gets_targets_its_groups_keyword() -> None:
    world = _world()
    keyword = {group.paintjobs: group.keyword for group in groups(world.paintjobs, TABLE)}

    assert sorted((record[TARGET_KEYWORDS], LOOSE_MOD in record) for record in _written(world, TARGET_KEYWORDS)) == sorted(
        [([keyword[(A, MADE)]], False), ([keyword[(B,)]], False), ([AUTHOR_KEYWORD], False)])


def test_each_item_gets_its_paintjobs_keywords_and_slots() -> None:
    world = _world()
    keyword = {group.paintjobs: group.keyword for group in groups(world.paintjobs, TABLE)}

    assert sorted((sorted(record[KEYWORDS]), record[ATTACH_PARENT_SLOTS]) for record in _written(world, KEYWORDS)) == sorted([
        (sorted([AUTHOR_KEYWORD, keyword[(A, MADE)], keyword[(B,)]]), [SLOT]), (sorted([AUTHOR_KEYWORD, keyword[(A, MADE)]]), [SLOT])])


def test_a_paintjob_no_item_gets_has_its_recipe_switched_off() -> None:
    assert [recipe[CONDITIONS] for recipe in _written(_world(), CREATED_OBJECT)] == [[NEVER]]


def test_the_patch_makes_one_keyword_per_group() -> None:
    assert sorted(keyword[EDITOR_ID] for keyword in _made(_world(), KYWD)) == ['FPJ_mod_A_000A01', 'FPJ_mod_B_000A02']


def test_the_patch_writes_a_made_no_paint_and_its_recipe() -> None:
    world = _world()
    [no_paint] = [omod for omod in _made(world, OMOD) if INCLUDES not in omod]
    [recipe] = _made(world, COBJ)

    assert (no_paint[FORM_KEY], no_paint[ATTACH_POINT], recipe[CREATED_OBJECT]) == (MADE, SLOT, MADE)


def test_an_item_with_no_template_gets_a_default_one_with_a_collection_of_its_default_paintjobs() -> None:
    world = _world()
    [collection] = _collections(world)

    assert [include[INCLUDED_MOD] for include in collection[INCLUDES]] == [A, MADE]
    assert _templates(world, 'X') == [{DEFAULT: True, INCLUDES: [{INCLUDED_MOD: collection[FORM_KEY], TEMPLATE_PICKS_ONE: True}]}]


def test_a_slot_whose_default_paintjobs_change_nothing_gets_no_collection_and_the_item_an_empty_default_template() -> None:
    world = _world()

    claims = Claims(frozenset({MADE}), ())

    assert (_collections(world, claims), _templates(world, 'X', claims)) == ([], [{DEFAULT: True}])


def test_power_armor_gets_no_collection_of_default_paintjobs_that_paint() -> None:
    claims = Claims(DEFAULTS, (), no_paints=frozenset({MADE}), power_armor=frozenset({'X'}))

    assert (_templates(_world(), 'X', claims), len(_collections(_world(), claims))) == ([{DEFAULT: True}], 1)


def test_the_collection_takes_the_place_of_an_omod_on_its_slot_that_it_holds_in_each_base_template() -> None:
    held = [{INCLUDED_MOD: A}, {INCLUDED_MOD: OTHER_SLOT_OMOD}]
    world = _world(templates=[{INCLUDES: held}, {INCLUDES: [{INCLUDED_MOD: B}]}, {PARENT_TEMPLATE: 0}])
    [collection] = _collections(world)

    assert _templates(world, 'X') == [
        {INCLUDES: [{INCLUDED_MOD: collection[FORM_KEY]}, {INCLUDED_MOD: OTHER_SLOT_OMOD}]}, {INCLUDES: [{INCLUDED_MOD: B}]},
        {PARENT_TEMPLATE: 0}]


def test_a_collection_no_template_holds_is_not_made() -> None:
    assert _collections(_world(templates=[{INCLUDES: [{INCLUDED_MOD: B}]}])) == []


def test_a_factions_paintjobs_go_into_a_new_child_of_each_base_template_tagged_with_its_keyword() -> None:
    world = _world(templates=[{INCLUDES: [{INCLUDED_MOD: A}]}, {PARENT_TEMPLATE: 0}, {INCLUDES: []}])
    claims = Claims(DEFAULTS, (RAIDERS,))
    raiders = {INCLUDES: [{INCLUDED_MOD: _collection_of(world, claims, 'FPJ_Raiders_'), TEMPLATE_PICKS_ONE: True}]}

    assert _templates(world, 'X', claims)[3:] == [
        {PARENT_TEMPLATE: 0, KEYWORDS: [RAIDER_KEYWORD], **raiders}, {PARENT_TEMPLATE: 2, KEYWORDS: [RAIDER_KEYWORD], **raiders}]


def test_a_base_template_a_keyword_picks_that_keeps_its_authors_omod_on_a_slot_gets_no_faction_paintjobs_there() -> None:
    world = _world(templates=[{KEYWORDS: [AUTHOR_KEYWORD], INCLUDES: [{INCLUDED_MOD: B}]}, {INCLUDES: [{INCLUDED_MOD: OTHER_SLOT_OMOD}]}])
    claims = Claims(DEFAULTS, (RAIDERS,))
    raiders = {INCLUDES: [{INCLUDED_MOD: _collection_of(world, claims, 'FPJ_Raiders_'), TEMPLATE_PICKS_ONE: True}]}

    assert _templates(world, 'X', claims)[2:] == [{PARENT_TEMPLATE: 1, KEYWORDS: [RAIDER_KEYWORD], **raiders}]


@pytest.mark.parametrize(('template', 'no_paints'), [
    ({KEYWORDS: [AUTHOR_KEYWORD], INCLUDES: [{INCLUDED_MOD: C}]}, frozenset({C})),
    ({INCLUDES: [{INCLUDED_MOD: B}]}, frozenset()),
], ids=['a keyword picks it but its OMOD is a no paint', 'no keyword picks it'])
def test_a_base_template_that_sets_no_look_gets_a_faction_child(template: JsonRecord, no_paints: frozenset[str]) -> None:
    world = _world(templates=[template])
    world = replace(world, paintjobs={key: replace(paintjob, remap=frozenset()) if key in no_paints else paintjob for key, paintjob in world.paintjobs.items()})
    claims = Claims(DEFAULTS, (RAIDERS,))

    assert [child[PARENT_TEMPLATE] for child in _templates(world, 'X', claims) if PARENT_TEMPLATE in child] == [0]


def test_a_template_that_carries_a_factions_keyword_takes_its_paintjobs_in_place_of_a_default_collection() -> None:
    world = _world(templates=[{INCLUDES: []}, {KEYWORDS: [OPERATORS_KEYWORD], INCLUDES: [{INCLUDED_MOD: OTHER_SLOT_OMOD}]}])
    claims = Claims(DEFAULTS, (OPERATORS,))
    operators = _collection_of(world, claims, 'FPJ_Operators_')

    assert _templates(world, 'X', claims)[1:] == [
        {KEYWORDS: [OPERATORS_KEYWORD], INCLUDES: [{INCLUDED_MOD: OTHER_SLOT_OMOD}, {INCLUDED_MOD: operators, TEMPLATE_PICKS_ONE: True}]}]


def test_the_patch_makes_a_factions_keyword_restricted_when_the_load_order_has_none() -> None:
    [keyword] = [keyword for keyword in _made(_world(), KYWD, Claims(DEFAULTS, (RAIDERS, OPERATORS))) if keyword.get(RECORD_FLAGS)]

    assert (keyword[FORM_KEY], keyword[RECORD_FLAGS]) == (RAIDER_KEYWORD, RESTRICTED)


def test_a_factions_list_gets_its_keyword_unless_it_carries_it() -> None:
    lists = [body for body in _written(_world(), FORM_KEY, Claims(DEFAULTS, (RAIDERS,))) if body[FORM_KEY] in {RAIDER_LIST, TAGGED_LIST}]

    assert lists == [{FORM_KEY: RAIDER_LIST, FILTER_KEYWORDS: [{FILTER_KEYWORD: RAIDER_KEYWORD, CHANCE: ALWAYS}]}]


def test_a_factions_paintjobs_go_only_to_the_items_its_lists_spawn() -> None:
    world = _world(templates=[{INCLUDES: []}])

    assert len(_templates(world, 'X', Claims(DEFAULTS, (replace(RAIDERS, items=frozenset({'Y'})),)))) == 1


def test_a_configured_keyword_that_is_not_restricted_is_refused() -> None:
    world = _world()
    world.records[OPERATORS_KEYWORD].body.pop(RECORD_FLAGS)

    with pytest.raises(ValueError, match='no restricted keyword'):
        records(world, TABLE, Claims(DEFAULTS, (OPERATORS,)))


def test_the_report_lists_each_craft_only_paintjob() -> None:
    lines = report(_world(), TABLE, CLAIMS)

    assert [line for line in lines if line.startswith('Craft only')] == ['Craft only: mod_B "mod_B"']


GUNNER_LIST, INNER_LIST, OWN_LIST = 'LG', 'LGI', 'LO'
GUNNERS_KEYWORD, HEAVY_KEYWORD = 'GK', 'HK'
BORROWING = Claim(
    faction=RAIDERS.faction, paintjobs=frozenset({B}), lists=frozenset(), items=frozenset(), borrowed=frozenset({GUNNER_LIST}),
    rewired=frozenset({'Leaf', 'Leveled', 'Template', 'Outfit'}), shared=frozenset({'Leveled', 'Template', 'Outfit'}),
    copied=frozenset({GUNNER_LIST, INNER_LIST}), rivals=frozenset({'DLC04_if_tmp_Gunners_Restricted'}))


def _borrowing_world() -> World:
    """A leaf NPC that takes its inventory from a template, and a leveled NPC that holds the template. The template and its outfit name
    a gunner list, which holds a list carrying the gunners' keyword and a heavy armor keyword. A raider list holds the gunner list."""
    world = _world()
    gear = [
        Record('Leaf', NPC, 'Leaf', {FORM_KEY: 'Leaf', TEMPLATE_FLAGS: 'Inventory', DEFAULT_TEMPLATE: 'Template'}),
        Record('Leveled', LVLN, 'Leveled', {FORM_KEY: 'Leveled', ENTRIES: [{ENTRY: {LEVEL: 1, REFERENCE: 'Template'}}]}),
        Record('Template', NPC, 'Template', {FORM_KEY: 'Template', ITEMS: [{ITEM: {ITEM: GUNNER_LIST, COUNT: 2}}], DEFAULT_OUTFIT: 'Outfit'}),
        Record('Outfit', OTFT, 'Outfit', {FORM_KEY: 'Outfit', ITEMS: [GUNNER_LIST, 'Armor']}),
        Record(GUNNER_LIST, LVLI, 'LL_Gunner', {FORM_KEY: GUNNER_LIST, FLAGS: ['CalculateForEachItemInCount'], ENTRIES: [{ENTRY: {REFERENCE: INNER_LIST}}]}),
        Record(INNER_LIST, LVLI, 'LL_Gunner_Inner', {
            FORM_KEY: INNER_LIST, ENTRIES: [{ENTRY: {REFERENCE: 'X'}}],
            FILTER_KEYWORDS: [{FILTER_KEYWORD: GUNNERS_KEYWORD, CHANCE: ALWAYS}, {FILTER_KEYWORD: HEAVY_KEYWORD, CHANCE: ALWAYS}]}),
        Record(GUNNERS_KEYWORD, KYWD, 'DLC04_if_tmp_Gunners_Restricted', {}), Record(HEAVY_KEYWORD, KYWD, 'if_tmp_armor_Heavy', {}),
        Record(OWN_LIST, LVLI, 'LL_Raider_Own', {FORM_KEY: OWN_LIST, ENTRIES: [{ENTRY: {REFERENCE: GUNNER_LIST}}]})]
    return replace(
        world, records={**world.records, **{record.form_key: record for record in gear}},
        lists={GUNNER_LIST: LeveledList(GUNNER_LIST, 'LL_Gunner', frozenset({'X'}), frozenset({INNER_LIST})),
               OWN_LIST: LeveledList(OWN_LIST, 'LL_Raider_Own', frozenset({'X'}), frozenset({GUNNER_LIST})),
               INNER_LIST: LeveledList(INNER_LIST, 'LL_Gunner_Inner', frozenset({'X'}))},
        gear={'Leaf': frozenset({'Template'}), 'Leveled': frozenset({'Template'}), 'Template': frozenset({GUNNER_LIST, 'Outfit'}),
              'Outfit': frozenset({GUNNER_LIST, 'Armor'})})


def _gear_written(claim: Claim) -> dict[str, JsonRecord]:
    """The NPCs, leveled NPCs, outfits and leveled lists the patch writes, by EditorID for a new record, else by FormKey."""
    written = records(_borrowing_world(), TABLE, Claims(DEFAULTS, (claim,)))
    made = {
        record.document[EDITOR_ID]: record.document for record in written
        if isinstance(record, medit.NewRecord) and record.record_type in {NPC, LVLN, OTFT, LVLI}}
    return made | {record[FORM_KEY]: record for record in written if isinstance(record, dict) and record.get(FORM_KEY) in claim.rewired}


COPIED_LISTS = ('FPJ_Raiders_LL_Gunner', 'FPJ_Raiders_LL_Gunner_Inner')


def test_a_copy_of_a_borrowed_list_carries_the_factions_keyword_and_holds_the_copies_of_the_lists_in_it() -> None:
    assert _gear_written(BORROWING)['FPJ_Raiders_LL_Gunner'] == {
        FORM_KEY: patch_form_key('FPJ_Raiders_LL_Gunner'), EDITOR_ID: 'FPJ_Raiders_LL_Gunner', FLAGS: ['CalculateForEachItemInCount'],
        ENTRIES: [{ENTRY: {REFERENCE: patch_form_key('FPJ_Raiders_LL_Gunner_Inner')}}],
        FILTER_KEYWORDS: [{FILTER_KEYWORD: RAIDER_KEYWORD, CHANCE: ALWAYS}]}


def test_a_copy_of_a_list_in_a_borrowed_list_drops_the_other_factions_keywords_and_keeps_the_rest() -> None:
    assert _gear_written(BORROWING)['FPJ_Raiders_LL_Gunner_Inner'] == {
        FORM_KEY: patch_form_key('FPJ_Raiders_LL_Gunner_Inner'), EDITOR_ID: 'FPJ_Raiders_LL_Gunner_Inner', ENTRIES: [{ENTRY: {REFERENCE: 'X'}}],
        FILTER_KEYWORDS: [{FILTER_KEYWORD: HEAVY_KEYWORD, CHANCE: ALWAYS}]}


def test_a_factions_gear_names_its_copies_and_is_otherwise_the_winning_copy() -> None:
    copy, leveled, template, outfit = (patch_form_key(f'FPJ_Raiders_{name}') for name in ('LL_Gunner', 'Leveled', 'Template', 'Outfit'))

    assert {key: body for key, body in _gear_written(BORROWING).items() if key not in COPIED_LISTS} == {
        'Leaf': {FORM_KEY: 'Leaf', TEMPLATE_FLAGS: 'Inventory', DEFAULT_TEMPLATE: 'Template', TRAIT_TEMPLATES: {INVENTORY_TEMPLATE: template}},
        'FPJ_Raiders_Leveled': {FORM_KEY: leveled, EDITOR_ID: 'FPJ_Raiders_Leveled', ENTRIES: [{ENTRY: {LEVEL: 1, REFERENCE: template}}]},
        'FPJ_Raiders_Template': {
            FORM_KEY: template, EDITOR_ID: 'FPJ_Raiders_Template', ITEMS: [{ITEM: {ITEM: copy, COUNT: 2}}], DEFAULT_OUTFIT: outfit},
        'FPJ_Raiders_Outfit': {FORM_KEY: outfit, EDITOR_ID: 'FPJ_Raiders_Outfit', ITEMS: [copy, 'Armor']}}


def test_a_factions_own_list_that_holds_a_list_it_copies_names_the_copy_and_carries_the_factions_keyword() -> None:
    claim = replace(
        BORROWING, lists=frozenset({OWN_LIST}), borrowed=frozenset(), rewired=frozenset({OWN_LIST}), shared=frozenset())

    assert _gear_written(claim)[OWN_LIST] == {
        FORM_KEY: OWN_LIST, ENTRIES: [{ENTRY: {REFERENCE: patch_form_key('FPJ_Raiders_LL_Gunner')}}],
        FILTER_KEYWORDS: [{FILTER_KEYWORD: RAIDER_KEYWORD, CHANCE: ALWAYS}]}


SET, STAND, LINING = 'Set', 'Stand', 'KLining'
SUITED = replace(RAIDERS, lists=frozenset(), items=frozenset(), rewired=frozenset({STAND, 'Boss'}), suits={STAND: {'X': {0: frozenset({B, C})}}})
SUIT_TABLE = {'X': frozenset({A, B, C, MADE})}


def _suit_world() -> World:
    """Item X as a power armor piece with a lining template and another, that a set list spawns with the lining's keyword. A stand
    holds a fusion core, the set list and a list of arms, and a boss NPC uses the stand."""
    world = _world(templates=[{KEYWORDS: [LINING], INCLUDES: []}, {KEYWORDS: ['KOther'], INCLUDES: []}])
    suit = [
        Record(SET, LVLI, 'LL_Set', {FORM_KEY: SET, ENTRIES: [{ENTRY: {REFERENCE: 'X'}}], FILTER_KEYWORDS: [{FILTER_KEYWORD: LINING}]}),
        Record(STAND, FURN, STAND, {FORM_KEY: STAND, ITEMS: [{ITEM: {ITEM: item, COUNT: 1}} for item in ('Core', SET, 'Arms')]}),
        Record('Boss', NPC, 'Boss', {FORM_KEY: 'Boss', POWER_ARMOR_STAND: STAND})]
    return replace(
        world, items={**world.items, 'X': replace(world.items['X'], is_power_armor=True)},
        records={**world.records, **{record.form_key: record for record in suit}},
        lists={SET: LeveledList(SET, 'LL_Set', frozenset({'X'})), 'Arms': LeveledList('Arms', 'LL_Arms', frozenset({'Y'}))},
        gear={'Boss': frozenset({STAND}), STAND: frozenset({'Core', SET, 'Arms'})})


def _suit_written(claim: Claim) -> dict[str, JsonRecord]:
    """The records the patch writes, by EditorID for a new record, else by FormKey."""
    written = records(_suit_world(), SUIT_TABLE, Claims(DEFAULTS, (claim,)))
    return {record.document[EDITOR_ID]: record.document for record in written if isinstance(record, medit.NewRecord)} | {
        record[FORM_KEY]: record for record in written if isinstance(record, dict) and FORM_KEY in record}


def _suit_keyword(paintjob: str) -> str:
    return patch_form_key(f'FPJ_if_tmp_PA_{_world().paintjobs[paintjob].editor_id}_{paintjob.partition(":")[0]}')


def _suit_copy(name: str, key: str) -> str:
    return f'FPJ_Stand_mod_{name}_{key.partition(":")[0]}'


def test_a_factions_stand_names_a_list_that_picks_one_copy_of_its_suit_per_paintjob_in_place_of_its_lists() -> None:
    written = _suit_written(SUITED)

    assert written[STAND][ITEMS] == [{ITEM: {ITEM: 'Core', COUNT: 1}}, {ITEM: {ITEM: patch_form_key('FPJ_Raiders_Stand_Suits'), COUNT: 1}}]
    assert written['FPJ_Raiders_Stand_Suits'][FLAGS] == [PICKS_ANY_LEVEL]
    assert [entry[ENTRY][REFERENCE] for entry in written['FPJ_Raiders_Stand_Suits'][ENTRIES]] == [
        patch_form_key(_suit_copy(name, key)) for name, key in (('B', B), ('C', C))]
    assert written['Boss'] == {FORM_KEY: 'Boss', POWER_ARMOR_STAND: STAND}


def test_a_copy_of_a_suit_spawns_each_list_its_stand_holds_and_carries_its_paintjobs_suit_keyword() -> None:
    copy = _suit_written(SUITED)[_suit_copy('B', B)]

    assert (copy[FLAGS], {entry[ENTRY][REFERENCE] for entry in copy[ENTRIES]}, copy[FILTER_KEYWORDS]) == (
        [USE_ALL], {SET, 'Arms'}, [{FILTER_KEYWORD: _suit_keyword(B), CHANCE: ALWAYS}])


def test_a_stand_whose_faction_wears_one_paintjob_names_its_copy() -> None:
    written = _suit_written(replace(SUITED, suits={STAND: {'X': {0: frozenset({B})}}}))

    assert written[STAND][ITEMS][1][ITEM][ITEM] == patch_form_key(_suit_copy('B', B))


def test_a_suit_paintjob_goes_into_a_child_of_each_base_template_its_suit_names_tagged_with_its_restricted_keyword() -> None:
    written = _suit_written(SUITED)

    assert written['X'][OBJECT_TEMPLATES][2:] == [
        {PARENT_TEMPLATE: 0, KEYWORDS: [_suit_keyword(key)], INCLUDES: [{INCLUDED_MOD: key, TEMPLATE_PICKS_ONE: True}]} for key in (B, C)]
    assert written[f'FPJ_if_tmp_PA_mod_B_{B.partition(":")[0]}'][RECORD_FLAGS] == RESTRICTED


def test_a_factions_copy_of_a_shared_stand_names_its_list_that_picks_a_copy_of_its_suit() -> None:
    written = _suit_written(replace(SUITED, shared=frozenset({STAND})))

    assert written['FPJ_Raiders_Stand'][ITEMS][1][ITEM][ITEM] == written['FPJ_Raiders_Stand_Suits'][FORM_KEY]


def test_a_stand_whose_wbdt_holds_only_its_bench_type_is_written_without_the_skill_the_record_index_reads_past_it() -> None:
    world = _suit_world()
    stand = world.records[STAND]
    body = {**stand.body, 'BenchType': 'PowerArmor', USES_SKILL: '88', WBDT_STATE: [BENCH_TYPE_ONLY]}
    world = replace(world, records={**world.records, STAND: replace(stand, body=body)})
    written = [record for record in records(world, SUIT_TABLE, Claims(DEFAULTS, (SUITED,))) if isinstance(record, dict) and record.get(FORM_KEY) == STAND]

    assert [(USES_SKILL in record, record[WBDT_STATE]) for record in written] == [(False, [BENCH_TYPE_ONLY])]
