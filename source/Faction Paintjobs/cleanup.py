"""Makes a replacer: its author's plugin under the same file name, cut by the cleanup rules.

A replacer's build runs it in the replacer's mod folder: cleanup.py <plugin> <author's mod>.
"""
import json
import logging
import sys
from dataclasses import dataclass
from pathlib import Path

import medit

HEADER = 'header'

log = logging.getLogger('cleanup')


@dataclass(frozen=True)
class Replacer:
    records: list[medit.JsonRecord]
    flags: list[str]


def replacer(header: medit.JsonRecord, records: list[medit.JsonRecord]) -> Replacer:
    return Replacer(records=records, flags=header['ModHeader'].get('Flags', []))


def _literal(text: str) -> str:
    return "'" + text.replace("'", "''") + "'"


def main(plugin: str, author: str, mod: str) -> None:
    rows = list(medit.select(
        f'SELECT record_type, body FROM records WHERE plugin = {_literal(plugin)} AND origin = {_literal(author)}'))
    [header] = [json.loads(row['body']) for row in rows if row['record_type'] == HEADER]
    made = replacer(header, [json.loads(row['body']) for row in rows if row['record_type'] != HEADER])
    patch = medit.make_patch_plugin(plugin, mod, made.records, flags=made.flags, replace=True)
    for diagnostic in patch.diagnostics:
        log.warning('%s: %s', diagnostic.form_key, diagnostic.message)
    log.info('%s: %d records from %s.', plugin, len(made.records), author)


if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO, format='%(message)s')
    _, plugin_arg, author_arg = sys.argv
    main(plugin_arg, author_arg, Path.cwd().name)
