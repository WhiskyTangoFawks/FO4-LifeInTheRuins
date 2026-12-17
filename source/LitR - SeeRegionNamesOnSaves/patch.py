"""Makes LitR - RegionNamesOnSaveFiles.esp: the winning copy of each cell that lacks a region Region Names on Save Files.esp gives it, with that region added back."""
import json
import logging
from collections.abc import Iterable

import medit

SOURCE = 'Region Names on Save Files.esp'
PATCH = 'LitR - RegionNamesOnSaveFiles.esp'
MOD = 'LitR - SeeRegionNamesOnSaves'
REGIONS = 'Regions'
FLAGS = 'MajorRecordFlagsRaw'
PARTIAL_FORM = 0x4000

log = logging.getLogger('regions')


def _literal(text: str) -> str:
    return "'" + text.replace("'", "''") + "'"


def _listed(texts: Iterable[str]) -> str:
    return ', '.join(_literal(text) for text in texts)


def _regions(cell: medit.JsonRecord) -> list[str]:
    return cell.get(REGIONS, [])


def _find_region_provider(candidates: list[medit.JsonRecord]) -> medit.JsonRecord | None:
    """Find the first non-partial-form cell the game sees, skipping partial forms."""
    for cell in candidates:
        if not (cell.get(FLAGS, 0) & PARTIAL_FORM):
            return cell
    return None


def _source_regions() -> dict[str, list[str]]:
    rows = list(medit.select(
        f"SELECT form_key, body FROM records WHERE is_active AND plugin = {_literal(SOURCE)} AND record_type = 'cell'"))
    if not rows:
        raise medit.MEditError(f'No active plugin {SOURCE} holds a cell.')
    return {row['form_key']: _regions(json.loads(row['body'])) for row in rows}


def _winning_cells(form_keys: list[str]) -> dict[str, medit.JsonRecord]:
    """Each cell's region provider, the patch's own excluded, skipping partial forms. A rebuild reads what the patch overrides."""
    rows = list(medit.select(
        f"SELECT form_key, plugin, body, load_order_idx FROM records WHERE is_active AND record_type = 'cell' "
        f"AND lower(plugin) <> lower({_literal(PATCH)}) AND form_key IN ({_listed(form_keys)}) "
        "ORDER BY form_key, load_order_idx DESC"))

    candidates_by_key = {}
    for row in rows:
        key = row['form_key']
        if key not in candidates_by_key:
            candidates_by_key[key] = []
        candidates_by_key[key].append(json.loads(row['body']))

    result = {}
    for form_key, candidates in candidates_by_key.items():
        provider = _find_region_provider(candidates)
        if provider:
            result[form_key] = provider

    return result


def _with_regions(cell: medit.JsonRecord, regions: list[str]) -> medit.JsonRecord | None:
    held = {region.lower() for region in _regions(cell)}
    missing = [region for region in regions if region.lower() not in held]
    return {**cell, REGIONS: _regions(cell) + missing} if missing else None


def main() -> None:
    logging.basicConfig(level=logging.INFO, format='%(message)s')
    source_regions = _source_regions()
    winners = _winning_cells(list(source_regions))
    cells = [cell for form_key, winner in winners.items() if (cell := _with_regions(winner, source_regions[form_key])) is not None]
    made = medit.make_patch_plugin(PATCH, MOD, cells, flags=[], replace=True)
    for diagnostic in made.diagnostics:
        log.warning('%s: %s', diagnostic.form_key, diagnostic.message)
    log.info('%s: %d of %d cells lacked a region.', PATCH, len(cells), len(source_regions))


if __name__ == '__main__':
    main()
