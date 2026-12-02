from claims import default_tier
from world import Paintjob

WORDS = frozenset({'Standard Paint', 'Rusted'})


def _paintjob(name: str, remap: frozenset[float] = frozenset({0.5})) -> Paintjob:
    return Paintjob(name, name, name, 'slot', frozenset(), frozenset(), remap, frozenset(), 0)


def test_the_default_tier_claims_a_paintjob_by_whole_words_in_its_name_ignoring_case() -> None:
    paintjobs = {name: _paintjob(name) for name in ('standard paint', 'Substandard Paint', 'Rusted Paintjob', 'Rustedness')}

    assert default_tier(paintjobs, WORDS) == {'standard paint', 'Rusted Paintjob'}


def test_the_default_tier_claims_each_no_paint_whatever_its_name() -> None:
    assert default_tier({'M': _paintjob('Mahogany', remap=frozenset())}, WORDS) == {'M'}
