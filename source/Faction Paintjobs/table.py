"""For each item, the paintjobs it gets: those that fit it, one per visible result."""
from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from world import Item, Paintjob, Swap, World

Table = Mapping[str, frozenset[str]]


@dataclass(frozen=True)
class Effect:
    """What a paintjob does to one item. One that does nothing to it clears its slot, as the slot's "no paint" does."""
    replacements: frozenset[Swap]
    remap: frozenset[float]
    other_effects: frozenset[str]
    clears: str | None


def table(world: World) -> Table:
    paintjobs = sorted(world.paintjobs.values(), key=lambda paintjob: paintjob.order)
    chosen = {item.form_key: choose(item, [paintjob for paintjob in paintjobs if fits(paintjob, item)]) for item in world.items.values()}
    return {form_key: given for form_key, given in chosen.items() if given}


def fits(paintjob: Paintjob, item: Item) -> bool:
    return fits_by_author(paintjob, item) or any(swap.original in item.materials for swap in paintjob.swaps)


def fits_by_author(paintjob: Paintjob, item: Item) -> bool:
    return paintjob.slot in item.slots and paintjob.target_keywords <= item.keywords


def choose(item: Item, fitting: Iterable[Paintjob]) -> frozenset[str]:
    """One paintjob per effect on the item; then each that another on its slot does more than goes."""
    by_effect: dict[Effect, Paintjob] = {}
    for paintjob in fitting:
        its_effect = effect(paintjob, item)
        held = by_effect.get(its_effect)
        if held is None or (paintjob.is_no_paint and not held.is_no_paint):
            by_effect[its_effect] = paintjob
    return frozenset(
        paintjob.form_key for its_effect, paintjob in by_effect.items()
        if its_effect.clears or not any(_does_more(other, its_effect, paintjob.slot, by_effect) for other in by_effect))


def effect(paintjob: Paintjob, item: Item) -> Effect:
    replacements = paintjob.swaps if not item.materials else frozenset(swap for swap in paintjob.swaps if swap.original in item.materials)
    does_nothing = not (replacements or paintjob.remap or paintjob.other_effects)
    return Effect(replacements, paintjob.remap, paintjob.other_effects, paintjob.slot if does_nothing else None)


def _does_more(other: Effect, than: Effect, slot: str, by_effect: Mapping[Effect, Paintjob]) -> bool:
    return (
        by_effect[other].slot == slot and other.remap == than.remap and other.other_effects == than.other_effects
        and other.replacements > than.replacements)
