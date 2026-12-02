from table import choose, fits
from world import Item, Material, Paintjob, Swap

WOOD = Material.of_path('wood.bgsm')
METAL = Material.of_path('metal.bgsm')
OTHER = Material.of_path('other.bgsm')
SLOT = 'paint'


def _paintjob(form_key: str, swaps: dict[Material, str], slot: str = SLOT, keywords: frozenset[str] = frozenset({'K'}), rank: int = 0) -> Paintjob:
    return Paintjob(
        form_key, form_key, slot, keywords, frozenset(Swap(original, replacement, None) for original, replacement in swaps.items()),
        frozenset(), frozenset(), rank)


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
    assert choose(_item(), [_paintjob('N', {}), _paintjob('A', {OTHER: 'x'})]) == {'N'}


def test_a_no_paint_stays_over_an_earlier_paintjob_that_does_nothing_to_the_item() -> None:
    assert choose(_item(), [_paintjob('A', {OTHER: 'x'}), _paintjob('N', {})]) == {'N'}
