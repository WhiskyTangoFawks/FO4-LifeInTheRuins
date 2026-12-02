import pytest

from claims import DEFAULT_TIER, Claims, claim, holds
from world import Config, Faction, Item, LeveledList, Paintjob, World

ITEM = 'I'
EPIC = Faction('Epic', 'if_Epic_Restricted', frozenset({'CustomItem'}), frozenset({'Gold'}))
RAIDERS = Faction('Raiders', None, frozenset({'Raider'}), frozenset({'Red', 'Rusted'}))
GUNNERS = Faction('Gunners', None, frozenset({'Gunner', 'Raider'}), frozenset({'Red'}))
CONFIG = Config(frozenset(), frozenset(), frozenset(), frozenset({'Standard Paint', 'Rusted'}), EPIC, (RAIDERS, GUNNERS))


def _paintjob(name: str, remap: frozenset[float] = frozenset({0.5})) -> Paintjob:
    return Paintjob(name, name, name, 'slot', frozenset(), frozenset(), remap, frozenset(), 0)


def _claims(names: list[str], lists: tuple[str, ...] = (), given: frozenset[str] | None = None) -> Claims:
    paintjobs = {name: _paintjob(name) for name in names}
    world = World(
        paintjobs, {ITEM: Item(ITEM, ITEM, frozenset(), frozenset(), frozenset())}, {}, {},
        {name: LeveledList(name, name, frozenset({ITEM})) for name in lists})
    return claim(world, {ITEM: frozenset(paintjobs) if given is None else given}, CONFIG)


def _by_tier(claims: Claims) -> dict[str, frozenset[str]]:
    return {DEFAULT_TIER: claims.default} | {each.faction.name: each.paintjobs for each in claims.tagged}


@pytest.mark.parametrize(('name', 'expected'), [
    ('standard paint', True), ('Substandard Paint', False), ('Rusted Paintjob', True), ('Rustedness', False),
    ('LLI_Raider_Weapons', True), ('DLC04ColaCars_RaiderA', True), ('LLI_Raiders', False), ('Container_Raider_Boss', True),
])
def test_a_name_holds_a_word_whole_ignoring_case_and_a_capital_starts_a_word(name: str, expected: bool) -> None:
    assert holds(name, ['Standard Paint', 'Rusted', 'Raider']) is expected


def test_the_default_tier_claims_each_no_paint_whatever_its_name() -> None:
    world = World({'M': _paintjob('Mahogany', remap=frozenset())}, {}, {}, {})

    assert claim(world, {}, CONFIG).default == {'M'}


def test_a_faction_claims_by_words_and_takes_its_paintjobs_from_the_default_and_epic_tiers() -> None:
    claims = _claims(['Standard Paint', 'Rusted', 'Gold', 'Red Gold', 'Blue'])

    assert _by_tier(claims) == {
        DEFAULT_TIER: {'Standard Paint'}, 'Epic': {'Gold'}, 'Raiders': {'Rusted', 'Red Gold'}, 'Gunners': {'Red Gold'}}


def test_no_faction_or_epic_tier_claims_a_no_paint() -> None:
    world = World({'R': _paintjob('Red', remap=frozenset())}, {}, {}, {})

    assert [each.paintjobs for each in claim(world, {}, CONFIG).tagged] == [frozenset()] * 3


def test_a_list_is_the_epic_tiers_else_the_first_factions_whose_words_its_name_holds() -> None:
    claims = _claims(['Red Gold', 'Gold'], lists=('LL_Raider_Guns', 'CustomItem_RaiderGun', 'LL_Gunner_Guns', 'LL_Settler_Guns'))

    assert {each.faction.name: each.lists for each in claims.tagged} == {
        'Epic': {'CustomItem_RaiderGun'}, 'Raiders': {'LL_Raider_Guns'}, 'Gunners': {'LL_Gunner_Guns'}}


def test_a_list_is_kept_only_if_it_spawns_an_item_with_one_of_its_factions_paintjobs() -> None:
    claims = _claims(['Red', 'Gold'], lists=('LL_Raider_Guns',), given=frozenset({'Gold'}))

    assert claims.tagged[1].lists == frozenset()


def test_a_factions_paintjobs_reach_the_items_its_lists_spawn_and_the_epic_tiers_reach_each_item() -> None:
    claims = _claims(['Red', 'Gold'], lists=('LL_Raider_Guns',))

    assert [each.items for each in claims.tagged] == [{ITEM}, {ITEM}, frozenset()]


def test_a_paintjob_that_reaches_no_item_in_the_world_is_craft_only() -> None:
    claims = _claims(['Standard Paint', 'Gold', 'Red', 'Acid Trip'])

    assert claims.craft_only({ITEM: frozenset({'Standard Paint', 'Gold', 'Red', 'Acid Trip'})}) == {'Red', 'Acid Trip'}
