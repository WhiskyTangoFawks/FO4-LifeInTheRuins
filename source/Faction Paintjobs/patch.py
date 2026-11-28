"""Makes Faction Paintjobs.esp: the paintjobs of each faction in config.json, on the NPCs and items that faction uses."""
import json
import logging
from collections.abc import Iterable, Iterator
from itertools import batched
from pathlib import Path

import medit

from config import load_config
from patcher import ITEM_TYPES, LEVELED_LIST, NPC, OUTFIT, PLUGIN, Record, build

MOD = 'Faction Paintjobs'
CONFIG = Path(__file__).with_name('config.json')
BATCH = 400

log = logging.getLogger('faction_paintjobs')


def _literal(text: str) -> str:
    return "'" + text.replace("'", "''") + "'"


def _listed(texts: Iterable[str]) -> str:
    return ', '.join(_literal(text) for text in texts)


def _record(row: medit.JsonRecord) -> Record:
    return Record(row['form_key'], row['editor_id'], row['record_type'], json.loads(row['body']))


class IndexWorld:
    """The load order as the record index holds it, with the patch's own plugin left out: a rebuild reads what the patch overrides."""

    def __init__(self) -> None:
        self._records: dict[str, Record | None] = {}
        self._lists_read = False

    def resolve(self, name: str) -> str | None:
        try:
            [named] = medit.resolve(name)
        except medit.MEditError as unresolved:
            log.debug('%s', unresolved)
            return None
        return named.form_key if isinstance(named, medit.RecordName) else None

    def record(self, form_key: str) -> Record | None:
        if not self._lists_read:
            self._lists_read = True
            self._keep(self._winners(f'record_type IN ({_listed((LEVELED_LIST, OUTFIT))})'))
        if form_key not in self._records:
            self._keep(self._winners(f'form_key = {_literal(form_key)}'))
            self._records.setdefault(form_key, None)
        return self._records[form_key]

    def npcs(self) -> Iterator[Record]:
        return self._winners(f'record_type = {_literal(NPC)}')

    def items(self) -> list[Record]:
        return [record for record_type in ITEM_TYPES for record in self.of_type(record_type)]

    def of_type(self, record_type: str) -> list[Record]:
        return self._keep(self._winners(f'record_type = {_literal(record_type)}'))

    def load_order(self) -> list[str]:
        rows = medit.select('SELECT plugin, min(load_order_idx) AS position FROM records WHERE is_active GROUP BY plugin ORDER BY position')
        return [row['plugin'] for row in rows]

    def _keep(self, records: Iterator[Record]) -> list[Record]:
        kept = list(records)
        self._records.update((record.form_key, record) for record in kept)
        return kept

    def _winners(self, condition: str) -> Iterator[Record]:
        """The winning copy of each record the condition selects, in batches: the keys first, then the bodies."""
        where = f'is_active AND lower(plugin) <> lower({_literal(PLUGIN)}) AND {condition}'
        form_keys = [row['form_key'] for row in medit.select(f'SELECT DISTINCT form_key FROM records WHERE {where}')]
        for batch in batched(form_keys, BATCH):
            rows = medit.select(
                'SELECT form_key, editor_id, record_type, body, load_order_idx FROM records '
                f'WHERE {where} AND form_key IN ({_listed(batch)}) ORDER BY load_order_idx')
            winning = {row['form_key']: row for row in rows}
            yield from (_record(row) for row in winning.values())


def main() -> None:
    logging.basicConfig(level=logging.INFO, format='%(message)s')
    built = build(load_config(CONFIG), IndexWorld())
    for warning in built.warnings:
        log.warning(warning)
    made = medit.make_patch_plugin(PLUGIN, MOD, built.records, flags=[], replace=True)
    for diagnostic in made.diagnostics:
        log.warning('%s: %s', diagnostic.form_key, diagnostic.message)
    log.info('%s: %d records.', PLUGIN, len(built.records))


if __name__ == '__main__':
    main()
