from dataclasses import replace

import pytest

from claims import DEFAULT_TIER, Claim, Claims, claim, holds
from world import LVLN, Config, Faction, Item, LeveledList, Paintjob, Record, World

ITEM = 'I'
EPIC = Faction('Epic', 'if_Epic_Restricted', frozenset({'CustomItem'}), frozenset({'Gold'}))
RAIDERS = Faction('Raiders', None, frozenset({'Raider'}), frozenset({'Red', 'Rusted'}), frozenset({'RaiderFaction'}))
GUNNERS = Faction('Gunners', None, frozenset({'Gunner', 'Raider'}), frozenset({'Red'}), frozenset({'GunnerFaction'}))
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


def _borrowing(
        npc_factions: dict[str, frozenset[str]], gear: dict[str, frozenset[str]], given: frozenset[str] = frozenset({'Red'}),
        leveled_npcs: tuple[str, ...] = ()) -> Claims:
    """The claims of a world where a list of each tier spawns an item of its own, named for the list, that gets the given paintjobs."""
    lists = ('LL_Raider_Guns', 'LL_Gunner_Guns', 'LL_Settler_Guns', 'CustomItem_Guns')
    world = World(
        {name: _paintjob(name) for name in ('Red', 'Rusted')}, {name: Item(name, name, frozenset(), frozenset(), frozenset()) for name in lists},
        {}, {key: Record(key, LVLN, key, {}) for key in leveled_npcs}, {name: LeveledList(name, name, frozenset({name})) for name in lists},
        npc_factions, gear)
    return claim(world, dict.fromkeys(lists, given), CONFIG)


def _rewired(claims: Claims) -> dict[str, tuple[frozenset[str], frozenset[str]]]:
    return {each.faction.name: (each.rewired, each.shared) for each in claims.tagged if each.rewired}


def test_a_factions_npc_borrows_another_factions_list_that_spawns_an_item_with_one_of_its_paintjobs_and_they_reach_its_items() -> None:
    claims = _borrowing(
        {'Gunner': frozenset({'GunnerFaction'})}, {'Gunner': frozenset({'LL_Raider_Guns', 'LL_Settler_Guns', 'CustomItem_Guns'})})
    [gunners] = [each for each in claims.tagged if each.faction is GUNNERS]

    assert (gunners.borrowed, gunners.items, _rewired(claims)) == (
        {'LL_Raider_Guns'}, {'LL_Gunner_Guns', 'LL_Raider_Guns'}, {'Gunners': ({'Gunner'}, frozenset())})


def test_an_npc_borrows_no_list_that_spawns_none_of_its_factions_paintjobs() -> None:
    claims = _borrowing({'Gunner': frozenset({'GunnerFaction'})}, {'Gunner': frozenset({'LL_Raider_Guns'})}, given=frozenset({'Rusted'}))

    assert _rewired(claims) == {}


def test_an_npc_in_several_factions_game_factions_is_the_first_factions() -> None:
    claims = _borrowing({'Both': frozenset({'GunnerFaction', 'RaiderFaction'})}, {'Both': frozenset({'LL_Gunner_Guns'})})

    assert _rewired(claims) == {'Raiders': ({'Both'}, frozenset())}


def test_the_gear_that_another_factions_npc_or_one_of_no_faction_uses_too_is_shared() -> None:
    claims = _borrowing(
        {'Gunner': frozenset({'GunnerFaction'}), 'Raider': frozenset({'RaiderFaction'}), 'Settler': frozenset()},
        {'Gunner': frozenset({'Template', 'Hat'}), 'Raider': frozenset({'Template'}), 'Template': frozenset({'Outfit'}),
         'Outfit': frozenset({'LL_Raider_Guns'}), 'Settler': frozenset({'Hat'}), 'Hat': frozenset({'LL_Raider_Guns'})})

    assert _rewired(claims) == {'Gunners': ({'Gunner', 'Template', 'Outfit', 'Hat'}, {'Template', 'Outfit', 'Hat'})}


def _list_claims(
        held: dict[str, set[str]], gear: dict[str, frozenset[str]], keywords: dict[str, frozenset[str]] | None = None,
        config: Config = CONFIG) -> Claim:
    """The gunners' claim, in a world where each list spawns an item named for it, and those of the lists it holds, each with "Red"."""
    def spawned(name: str) -> frozenset[str]:
        return frozenset({name}).union(*(spawned(inner) for inner in held[name]))

    world = World(
        {'Red': _paintjob('Red')}, {name: Item(name, name, frozenset(), frozenset(), frozenset()) for name in held}, {}, {},
        {name: LeveledList(name, name, spawned(name), frozenset(held[name]), (keywords or {}).get(name, frozenset())) for name in held},
        {'Gunner': frozenset({'GunnerFaction'})} if gear else {}, gear)
    [gunners] = [each for each in claim(world, dict.fromkeys(held, frozenset({'Red'})), config).tagged if each.faction.name == 'Gunners']
    return gunners


def test_a_faction_copies_a_list_it_borrows_and_each_list_in_it_on_the_way_to_another_factions_list() -> None:
    gunners = _list_claims(
        {'LL_Raider_Guns': {'LL_Mid', 'LL_Plain'}, 'LL_Mid': {'LL_Raider_Pistols'}, 'LL_Raider_Pistols': set(), 'LL_Plain': set()},
        {'Gunner': frozenset({'LL_Raider_Guns'})})

    assert gunners.copied == {'LL_Raider_Guns', 'LL_Mid', 'LL_Raider_Pistols'}


def test_a_factions_own_list_that_holds_another_factions_list_names_its_copy_of_it() -> None:
    gunners = _list_claims({'LL_Gunner_Armor': {'LL_Mid'}, 'LL_Mid': {'LL_Raider_Legs'}, 'LL_Raider_Legs': set()}, {})

    assert (gunners.copied, gunners.rewired, gunners.borrowed) == ({'LL_Mid', 'LL_Raider_Legs'}, {'LL_Gunner_Armor'}, frozenset())


def test_a_faction_copies_a_list_that_carries_another_factions_keyword_in_the_load_order_and_names_that_keyword_a_rival() -> None:
    config = replace(CONFIG, factions=(replace(RAIDERS, keyword='if_tmp_Raider_Restricted'), GUNNERS))
    gunners = _list_claims(
        {'LL_Raider_Guns': {'LL_Plain'}, 'LL_Plain': set()}, {'Gunner': frozenset({'LL_Raider_Guns'})},
        {'LL_Plain': frozenset({'if_tmp_Raider_Restricted'})}, config)

    assert (gunners.copied, gunners.rivals) == ({'LL_Raider_Guns', 'LL_Plain'}, {'if_tmp_Raider_Restricted'})


def test_a_leveled_npc_on_the_way_is_shared_though_only_the_faction_uses_it() -> None:
    claims = _borrowing(
        {'Gunner': frozenset({'GunnerFaction'})}, {'Gunner': frozenset({'Leveled'}), 'Leveled': frozenset({'LL_Raider_Guns'})},
        leveled_npcs=('Leveled',))

    assert _rewired(claims) == {'Gunners': ({'Gunner', 'Leveled'}, {'Leveled'})}


def test_a_record_on_the_way_that_names_no_copy_is_not_rewired() -> None:
    claims = _borrowing(
        {'Gunner': frozenset({'GunnerFaction'})}, {'Gunner': frozenset({'Template'}), 'Template': frozenset({'LL_Raider_Guns'})})

    assert _rewired(claims) == {'Gunners': ({'Template'}, frozenset())}
