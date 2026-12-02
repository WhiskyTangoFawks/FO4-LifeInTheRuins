import medit
from medit import JsonRecord

from patch import (
    CONDITIONS,
    EDITOR_ID,
    FORM_KEY,
    LOOSE_MOD,
    NEVER,
    PARENT_TEMPLATE,
    TEMPLATE_PICKS_ONE,
    groups,
    records,
)
from world import (
    ATTACH_PARENT_SLOTS,
    ATTACH_POINT,
    COBJ,
    CREATED_OBJECT,
    DEFAULT,
    INCLUDED_MOD,
    INCLUDES,
    KEYWORDS,
    KYWD,
    OBJECT_TEMPLATES,
    OBJECT_TYPE,
    OMOD,
    TARGET_KEYWORDS,
    WEAP,
    Item,
    Paintjob,
    Record,
    World,
)

SLOT = 'paint'
A, B, C = '000A01:Paint.esp', '000A02:Paint.esp', '000A03:Paint.esp'
MADE = '000A04:Faction Paintjobs.esp'
AUTHOR_KEYWORD = 'K'
TABLE = {'X': frozenset({A, B, MADE}), 'Y': frozenset({A, MADE})}
DEFAULTS = frozenset({A, MADE})
OTHER_SLOT_OMOD = 'O'


def _paintjob(form_key: str, rank: int, editor_id: str, remap: frozenset[float]) -> Paintjob:
    return Paintjob(form_key, editor_id, editor_id, SLOT, frozenset({AUTHOR_KEYWORD}), frozenset(), remap, frozenset(), rank)


def _world(editor_ids: tuple[str, str, str] = ('mod_A', 'mod_B', 'mod_C'), templates: list[JsonRecord] | None = None) -> World:
    """Three paintjobs from the load order, and a "no paint" made for their slot."""
    paintjobs = {key: _paintjob(key, rank, editor_id, frozenset({0.5})) for rank, (key, editor_id) in enumerate(zip((A, B, C), editor_ids, strict=True))}
    paintjobs[MADE] = _paintjob(MADE, 3, 'FPJ_NoPaint', frozenset())
    items = {key: Item(key, key, frozenset(), frozenset(), frozenset()) for key in ('X', 'Y')}
    bodies = [
        Record(key, OMOD, '', {OBJECT_TYPE: 'ArmorModification', ATTACH_POINT: SLOT, TARGET_KEYWORDS: [AUTHOR_KEYWORD], LOOSE_MOD: 'L'})
        for key in (A, B, C)]
    bodies += [Record(key, WEAP, '', {FORM_KEY: key, KEYWORDS: [AUTHOR_KEYWORD], **({OBJECT_TEMPLATES: templates} if templates else {})}) for key in items]
    bodies += [
        Record('RC', COBJ, '', {CREATED_OBJECT: C}), Record(SLOT, KYWD, 'ap_paint', {}),
        Record(OTHER_SLOT_OMOD, OMOD, '', {ATTACH_POINT: 'scope'})]
    return World(paintjobs, items, {A: (), B: (), C: ('RC',), MADE: ()}, {record.form_key: record for record in bodies})


def _written(world: World, field: str, defaults: frozenset[str] = DEFAULTS) -> list[JsonRecord]:
    return [record for record in records(world, TABLE, defaults) if isinstance(record, dict) and field in record]


def _made(world: World, record_type: str, defaults: frozenset[str] = DEFAULTS) -> list[JsonRecord]:
    return [
        record.document for record in records(world, TABLE, defaults)
        if isinstance(record, medit.NewRecord) and record.record_type == record_type]


def _collections(world: World, defaults: frozenset[str] = DEFAULTS) -> list[JsonRecord]:
    return [omod for omod in _made(world, OMOD, defaults) if INCLUDES in omod]


def _templates(world: World, item: str, defaults: frozenset[str] = DEFAULTS) -> list[JsonRecord]:
    [body] = [body for body in _written(world, KEYWORDS, defaults) if body[FORM_KEY] == item]
    return body[OBJECT_TEMPLATES]


def test_paintjobs_that_go_to_the_same_items_share_one_keyword_named_for_the_earliest() -> None:
    made = groups(_world().paintjobs, {'X': frozenset({A, B}), 'Y': frozenset({A, B})})

    assert [(group.editor_id, group.paintjobs) for group in made] == [('FPJ_mod_A_000A01', (A, B))]


def test_paintjobs_that_share_an_editor_id_get_keywords_of_their_own() -> None:
    made = groups(_world(('mod_Black', 'mod_Black', 'mod_C')).paintjobs, TABLE)

    assert len({group.keyword for group in made}) == 2


def test_each_paintjob_targets_its_groups_keyword_and_has_no_loose_mod() -> None:
    world = _world()
    keyword = {group.paintjobs: group.keyword for group in groups(world.paintjobs, TABLE)}

    assert sorted((record[TARGET_KEYWORDS], LOOSE_MOD in record) for record in _written(world, TARGET_KEYWORDS)) == sorted(
        [([keyword[(A, MADE)]], False), ([keyword[(B,)]], False)])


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

    assert (_collections(world, frozenset({MADE})), _templates(world, 'X', frozenset({MADE}))) == ([], [{DEFAULT: True}])


def test_the_collection_takes_the_place_of_an_omod_on_its_slot_that_it_holds_in_each_base_template() -> None:
    held = [{INCLUDED_MOD: A}, {INCLUDED_MOD: OTHER_SLOT_OMOD}]
    world = _world(templates=[{INCLUDES: held}, {INCLUDES: [{INCLUDED_MOD: B}]}, {PARENT_TEMPLATE: 0}])
    [collection] = _collections(world)

    assert _templates(world, 'X') == [
        {INCLUDES: [{INCLUDED_MOD: collection[FORM_KEY]}, {INCLUDED_MOD: OTHER_SLOT_OMOD}]}, {INCLUDES: [{INCLUDED_MOD: B}]},
        {PARENT_TEMPLATE: 0}]


def test_a_collection_no_template_holds_is_not_made() -> None:
    assert _collections(_world(templates=[{INCLUDES: [{INCLUDED_MOD: B}]}])) == []
