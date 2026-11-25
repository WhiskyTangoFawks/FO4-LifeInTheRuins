from patch import FLAGS, PARTIAL_FORM, REGIONS, _find_region_provider

Cell = dict[str, int | list[str]]


def _cell(flags: int, regions: list[str]) -> Cell:
    return {FLAGS: flags, REGIONS: regions}


def test_skips_partial_form_to_find_winning_override() -> None:
    provider = _cell(0, ['FrostValley'])

    assert _find_region_provider([_cell(PARTIAL_FORM, []), provider]) is provider


def test_returns_none_if_all_partial_form() -> None:
    assert _find_region_provider([_cell(PARTIAL_FORM, [])]) is None


def test_returns_first_non_partial_regardless_of_regions() -> None:
    first = _cell(0, [])

    assert _find_region_provider([_cell(PARTIAL_FORM, []), first, _cell(0, ['FrostValley'])]) is first


def test_partial_form_with_other_flags_is_skipped() -> None:
    provider = _cell(0, ['FrostValley'])

    assert _find_region_provider([_cell(PARTIAL_FORM | 0x200, []), provider]) is provider
