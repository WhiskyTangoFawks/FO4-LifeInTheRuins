import medit
from medit import JsonRecord

from patch import (
    CONDITIONS,
    EDITOR_ID,
    FORM_KEY,
    LOOSE_MOD,
    NEVER,
    groups,
    records,
)
from table import Table
from world import (
    ATTACH_PARENT_SLOTS,
    ATTACH_POINT,
    COBJ,
    CREATED_OBJECT,
    KEYWORDS,
    KYWD,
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
AUTHOR_KEYWORD = 'K'
TABLE = {'X': frozenset({A, B}), 'Y': frozenset({A})}


def _paintjob(form_key: str, rank: int, editor_id: str, remap: frozenset[float]) -> Paintjob:
    return Paintjob(form_key, editor_id, SLOT, frozenset({AUTHOR_KEYWORD}), frozenset(), remap, frozenset(), rank)


def _world(editor_ids: tuple[str, str, str] = ('mod_A', 'mod_B', 'mod_C'), no_paint: str | None = None) -> World:
    paintjobs = {
        key: _paintjob(key, rank, editor_id, frozenset() if key == no_paint else frozenset({0.5}))
        for rank, (key, editor_id) in enumerate(zip((A, B, C), editor_ids, strict=True))}
    items = {key: Item(key, key, frozenset(), frozenset(), frozenset()) for key in ('X', 'Y')}
    bodies = [Record(key, OMOD, '', {OBJECT_TYPE: 'ArmorModification', TARGET_KEYWORDS: [AUTHOR_KEYWORD], LOOSE_MOD: 'L'}) for key in paintjobs]
    bodies += [Record(key, WEAP, '', {KEYWORDS: [AUTHOR_KEYWORD]}) for key in items]
    bodies += [Record('RC', COBJ, '', {CREATED_OBJECT: C}), Record(SLOT, KYWD, 'ap_paint', {})]
    return World(paintjobs, items, {A: (), B: (), C: ('RC',)}, {record.form_key: record for record in bodies})


def _written(world: World, chosen: Table, field: str) -> list[JsonRecord]:
    return [record for record in records(world, chosen) if isinstance(record, dict) and field in record]


def _made(world: World, chosen: Table, record_type: str) -> list[JsonRecord]:
    return [record.document for record in records(world, chosen) if isinstance(record, medit.NewRecord) and record.record_type == record_type]


def test_paintjobs_that_go_to_the_same_items_share_one_keyword_named_for_the_earliest() -> None:
    made = groups(_world().paintjobs, {'X': frozenset({A, B}), 'Y': frozenset({A, B})})

    assert [(group.editor_id, group.paintjobs) for group in made] == [('FPJ_mod_A_000A01', (A, B))]


def test_paintjobs_that_share_an_editor_id_get_keywords_of_their_own() -> None:
    made = groups(_world(('mod_Black', 'mod_Black', 'mod_C')).paintjobs, TABLE)

    assert len({group.keyword for group in made}) == 2


def test_each_paintjob_targets_its_groups_keyword_and_has_no_loose_mod() -> None:
    world = _world()
    keyword = {group.paintjobs: group.keyword for group in groups(world.paintjobs, TABLE)}

    assert sorted((record[TARGET_KEYWORDS], LOOSE_MOD in record) for record in _written(world, TABLE, TARGET_KEYWORDS)) == sorted(
        [([keyword[(A,)]], False), ([keyword[(B,)]], False)])


def test_each_item_gets_its_paintjobs_keywords_and_slots() -> None:
    world = _world()
    keyword = {group.paintjobs: group.keyword for group in groups(world.paintjobs, TABLE)}

    assert sorted((sorted(record[KEYWORDS]), record[ATTACH_PARENT_SLOTS]) for record in _written(world, TABLE, KEYWORDS)) == sorted([
        (sorted([AUTHOR_KEYWORD, keyword[(A,)], keyword[(B,)]]), [SLOT]), (sorted([AUTHOR_KEYWORD, keyword[(A,)]]), [SLOT])])


def test_a_paintjob_no_item_gets_has_its_recipe_switched_off() -> None:
    assert [recipe[CONDITIONS] for recipe in _written(_world(), TABLE, CREATED_OBJECT)] == [[NEVER]]


def test_the_patch_makes_one_keyword_per_group() -> None:
    assert sorted(keyword[EDITOR_ID] for keyword in _made(_world(), TABLE, KYWD)) == ['FPJ_mod_A_000A01', 'FPJ_mod_B_000A02']


def test_a_slot_the_load_order_has_no_no_paint_for_gets_one_on_every_item_that_takes_it() -> None:
    world = _world()
    [no_paint] = _made(world, TABLE, OMOD)
    [recipe] = _made(world, TABLE, COBJ)
    items = _written(world, TABLE, KEYWORDS)

    assert (no_paint[ATTACH_POINT], recipe[CREATED_OBJECT]) == (SLOT, no_paint[FORM_KEY])
    assert all(set(no_paint[TARGET_KEYWORDS]) <= set(item[KEYWORDS]) for item in items)


def test_a_slot_the_load_order_has_a_no_paint_for_gets_none_made() -> None:
    assert _made(_world(no_paint=C), TABLE, OMOD) == []
