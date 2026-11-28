"""The configuration: the factions the patcher builds, and what decides each one's NPCs and paintjobs."""
import json
import re
from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

NAME = re.compile(r'[A-Za-z][A-Za-z0-9]*')
FIELDS = {'name', 'game_factions', 'name_patterns', 'paintjobs', 'keyword'}


class ConfigError(Exception):
    pass


@dataclass(frozen=True)
class Faction:
    """name: the faction's name in the editor IDs the patch makes. game_factions: the editor IDs of the game factions whose
    members are its NPCs. name_patterns: regular expressions on editor IDs that find its NPCs among those with no game faction.
    paintjobs: editor IDs or FormKeys. keyword: the editor ID of a filter keyword the game already has, when the faction is not
    to get a new one."""
    name: str
    game_factions: tuple[str, ...]
    name_patterns: tuple[str, ...]
    paintjobs: tuple[str, ...]
    keyword: str | None


@dataclass(frozen=True)
class Config:
    factions: tuple[Faction, ...]


def load_config(path: Path) -> Config:
    return parse_config(json.loads(path.read_text(encoding='utf-8')))


def parse_config(raw: object) -> Config:
    if not isinstance(raw, Mapping) or set(raw) != {'factions'} or not isinstance(raw['factions'], list):
        raise ConfigError('The configuration is an object with one key, factions, a list.')
    factions = tuple(_faction(entry) for entry in raw['factions'])
    unique = (
        ('name', [faction.name for faction in factions]),
        ('keyword', [faction.keyword for faction in factions if faction.keyword]))
    for field, held in unique:
        for value, count in Counter(held).items():
            if count > 1:
                raise ConfigError(f'Two factions have the {field} {value}.')
    return Config(factions)


def _faction(entry: object) -> Faction:
    if not isinstance(entry, Mapping):
        raise ConfigError(f'A faction is an object, not {entry!r}.')
    unknown = set(entry) - FIELDS
    if unknown:
        raise ConfigError(f'A faction has no {sorted(unknown)}: it has {sorted(FIELDS)}.')
    for field in ('name', 'paintjobs'):
        if field not in entry:
            raise ConfigError(f'A faction needs {field}: {entry!r}.')
    name = entry['name']
    if not isinstance(name, str) or not NAME.fullmatch(name):
        raise ConfigError(f'A faction name is letters and digits, not {name!r}.')
    keyword = entry.get('keyword')
    if keyword is not None and not isinstance(keyword, str):
        raise ConfigError(f'{name}: keyword is an editor ID, not {keyword!r}.')
    name_patterns = _strings(name, entry, 'name_patterns')
    for pattern in name_patterns:
        try:
            re.compile(pattern)
        except re.error as invalid:
            raise ConfigError(f'{name}: {pattern!r} is not a regular expression: {invalid}.') from invalid
    return Faction(
        name=name, game_factions=_strings(name, entry, 'game_factions'), name_patterns=name_patterns,
        paintjobs=_strings(name, entry, 'paintjobs'), keyword=keyword)


def _strings(name: str, entry: Mapping[str, object], field: str) -> tuple[str, ...]:
    values = entry.get(field, [])
    if not isinstance(values, list) or not all(isinstance(value, str) for value in values):
        raise ConfigError(f'{name}: {field} is a list of strings, not {values!r}.')
    return tuple(values)
