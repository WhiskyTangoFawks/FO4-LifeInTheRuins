from table import choose, fits, table, with_no_paints
from world import KYWD, Item, Material, Paintjob, Record, Swap, World

WOOD = Material.of_path('wood.bgsm')
METAL = Material.of_path('metal.bgsm')
OTHER = Material.of_path('other.bgsm')
SLOT = 'paint'
FOREIGN = frozenset({'X'})


def _swaps(swaps: dict[Material, str]) -> frozenset[Swap]:
    return frozenset(Swap(original, replacement, None) for original, replacement in swaps.items())


def _paintjob(
        form_key: str, swaps: dict[Material, str], slot: str = SLOT, keywords: frozenset[str] = frozenset({'K'}), rank: int = 0,
        removals: dict[Material, str] | None = None) -> Paintjob:
    return Paintjob(form_key, form_key, form_key, slot, keywords, _swaps(swaps), frozenset(), frozenset(), rank, _swaps(removals or {}))


def _item(materials: frozenset[Material] = frozenset({WOOD, METAL}), keywords: frozenset[str] = frozenset({'K'})) -> Item:
    return Item('I', 'I', frozenset({SLOT}), keywords, materials)


def test_a_paintjob_fits_an_item_with_its_slot_and_all_its_keywords() -> None:
    paintjob = _paintjob('P', {}, keywords=frozenset({'K', 'L'}))

    assert (fits(paintjob, _item(keywords=frozenset({'K', 'L'}))), fits(paintjob, _item())) == (True, False)


def test_a_paintjob_fits_an_item_that_uses_a_material_it_swaps() -> None:
    assert fits(_paintjob('P', {WOOD: 'oak'}, slot='other', keywords=frozenset({'X'})), _item())


def test_of_two_paintjobs_that_do_the_same_the_one_given_first_stays() -> None:
    assert choose(_item(), [_paintjob('A', {WOOD: 'oak'}), _paintjob('B', {WOOD: 'oak'})]) == {'A'}


def test_two_paintjobs_that_look_the_same_on_different_slots_are_one() -> None:
    assert choose(_item(), [_paintjob('A', {WOOD: 'oak'}), _paintjob('B', {WOOD: 'oak'}, slot='other')]) == {'A'}


def test_swaps_for_materials_the_item_lacks_make_no_difference() -> None:
    assert choose(_item(), [_paintjob('A', {WOOD: 'oak'}), _paintjob('B', {WOOD: 'oak', OTHER: 'x'})]) == {'A'}


def test_removals_of_swaps_for_materials_the_item_lacks_make_no_difference() -> None:
    assert choose(_item(), [_paintjob('A', {WOOD: 'oak'}, removals={OTHER: 'x'}), _paintjob('B', {WOOD: 'oak'}, removals={OTHER: 'y'})]) == {'A'}


def test_a_removal_of_a_swap_for_a_material_the_item_has_makes_a_difference() -> None:
    assert choose(_item(), [_paintjob('A', {WOOD: 'oak'}, removals={METAL: 'x'}), _paintjob('B', {WOOD: 'oak'}, removals={OTHER: 'y'})]) == {'A', 'B'}


def test_on_an_item_whose_records_name_no_material_all_swaps_count() -> None:
    assert choose(_item(frozenset()), [_paintjob('A', {WOOD: 'oak'}), _paintjob('B', {WOOD: 'oak', OTHER: 'x'})]) == {'B'}


def test_a_paintjob_goes_when_another_on_its_slot_does_the_same_and_more() -> None:
    assert choose(_item(), [_paintjob('A', {WOOD: 'oak'}), _paintjob('B', {WOOD: 'oak', METAL: 'steel'})]) == {'B'}


def test_a_paintjob_stays_when_one_on_another_slot_does_the_same_and_more() -> None:
    lesser, greater = _paintjob('A', {WOOD: 'oak'}), _paintjob('B', {WOOD: 'oak', METAL: 'steel'}, slot='other')

    assert choose(_item(), [lesser, greater]) == {'A', 'B'}


def test_a_no_paint_never_goes() -> None:
    assert choose(_item(), [_paintjob('N', {}), _paintjob('A', {WOOD: 'oak'})]) == {'N', 'A'}


def test_a_paintjob_that_does_nothing_to_the_item_looks_the_same_as_its_slots_no_paint() -> None:
    assert choose(_item(), [_paintjob('N', {}), _paintjob('A', {OTHER: 'x'}), _paintjob('B', {WOOD: 'oak'})]) == {'N', 'B'}


def test_a_no_paint_stays_over_an_earlier_paintjob_that_does_nothing_to_the_item() -> None:
    assert choose(_item(), [_paintjob('A', {OTHER: 'x'}), _paintjob('N', {}), _paintjob('B', {WOOD: 'oak'})]) == {'N', 'B'}


def test_a_slot_where_nothing_chosen_changes_how_the_item_looks_goes_with_its_no_paint() -> None:
    assert choose(_item(), [_paintjob('A', {WOOD: 'oak'}), _paintjob('B', {WOOD: 'oak'}, slot='other'), _paintjob('N', {}, slot='other')]) == {'A'}


def _table(*paintjobs: Paintjob, item: Item | None = None) -> frozenset[str]:
    item = item or _item()
    return table(World({paintjob.form_key: paintjob for paintjob in paintjobs}, {item.form_key: item}, {}, {}))[item.form_key]


def test_of_two_slots_that_change_the_same_material_the_item_keeps_the_one_its_author_gave_it() -> None:
    theirs = [_paintjob(key, {WOOD: key}, slot='other', keywords=FOREIGN) for key in ('B', 'C')]

    assert _table(_paintjob('A', {WOOD: 'oak'}), *theirs) == {'A'}


def test_a_slot_whose_only_change_comes_by_material_is_not_the_authors_though_the_item_has_it() -> None:
    item = Item('I', 'I', frozenset({SLOT, 'other'}), frozenset({'K'}), frozenset({WOOD, METAL}))
    do_nothing = [_paintjob(key, {OTHER: key}, slot='other') for key in ('S1', 'S2')]
    borrowed = _paintjob('B', {WOOD: 'pack'}, slot='other', keywords=FOREIGN)

    assert _table(_paintjob('A', {WOOD: 'pack'}), *do_nothing, borrowed, item=item) == {'A'}


def test_of_two_slots_the_item_was_not_given_the_one_with_more_paintjobs_on_it_stays() -> None:
    fewer = _paintjob('A', {WOOD: 'oak'}, slot='one', keywords=FOREIGN)
    more = [_paintjob(key, {WOOD: key}, slot='two', keywords=FOREIGN) for key in ('B', 'C')]

    assert _table(fewer, *more) == {'B', 'C'}


def test_slots_that_change_different_materials_stack() -> None:
    assert _table(_paintjob('A', {WOOD: 'oak'}), _paintjob('B', {METAL: 'steel'}, slot='other', keywords=FOREIGN)) == {'A', 'B'}


def test_a_no_paint_fits_every_item_that_takes_its_slot() -> None:
    assert _table(_paintjob('A', {WOOD: 'oak'}, slot='other', keywords=FOREIGN), _paintjob('N', {}, slot='other', keywords=FOREIGN)) == {'A', 'N'}


def test_a_slot_the_load_order_has_no_no_paint_for_gets_one_made_that_loads_after_all() -> None:
    paintjobs = [_paintjob('A', {WOOD: 'oak'}, rank=4), _paintjob('B', {WOOD: 'oak'}, slot='other'), _paintjob('N', {}, slot='other')]
    world = World({paintjob.form_key: paintjob for paintjob in paintjobs}, {}, {}, {SLOT: Record(SLOT, KYWD, 'ap_paint', {})})
    made = [paintjob for key, paintjob in with_no_paints(world).paintjobs.items() if key not in world.paintjobs]

    assert [(paintjob.slot, paintjob.is_no_paint, paintjob.load_rank) for paintjob in made] == [(SLOT, True, 5)]
    assert with_no_paints(world).recipes[made[0].form_key] == ()
