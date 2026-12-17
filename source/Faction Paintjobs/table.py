"""For each item, the paintjobs it gets: those that fit it on one slot per material, one per visible result."""
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, replace

from world import (
    Item,
    Material,
    Paintjob,
    Swap,
    World,
    made_editor_id,
    patch_form_key,
)

NO_PAINT = 'No Paint'

Table = Mapping[str, frozenset[str]]


@dataclass(frozen=True)
class Effect:
    """What a paintjob does to one item. One that does nothing to it clears its slot, as the slot's "no paint" does."""
    replacements: frozenset[Swap]
    removals: frozenset[Swap]
    remap: frozenset[float]
    other_effects: frozenset[str]
    clears: str | None


def with_no_paints(world: World) -> World:
    """The world, with a "no paint" made for each slot that paintjobs use and the load order has none for. It loads after all."""
    slots = {paintjob.slot for paintjob in world.paintjobs.values()} - {
        paintjob.slot for paintjob in world.paintjobs.values() if paintjob.is_no_paint}
    after_all = max((paintjob.load_rank for paintjob in world.paintjobs.values()), default=0) + 1
    made: dict[str, Paintjob] = {}
    for slot in slots:
        editor_id = made_editor_id(f'NoPaint_{world.records[slot].editor_id}', slot)
        made[patch_form_key(editor_id)] = Paintjob(
            patch_form_key(editor_id), editor_id, NO_PAINT, slot, frozenset(), frozenset(), frozenset(), frozenset(), after_all)
    return replace(world, paintjobs={**world.paintjobs, **made}, recipes={**world.recipes, **dict.fromkeys(made, ())})


def table(world: World) -> Table:
    paintjobs = sorted(world.paintjobs.values(), key=lambda paintjob: paintjob.order)
    chosen = {item.form_key: choose(item, _offered(item, paintjobs)) for item in world.items.values()}
    return {form_key: given for form_key, given in chosen.items() if given}


def _offered(item: Item, paintjobs: Sequence[Paintjob]) -> list[Paintjob]:
    """The paintjobs that fit the item on the slots it keeps, and each kept slot's "no paint", in the order given."""
    fitting = [paintjob for paintjob in paintjobs if fits(paintjob, item)]
    fitting_keys = {paintjob.form_key for paintjob in fitting}
    slots = _kept_slots(item, fitting)
    return [paintjob for paintjob in paintjobs if paintjob.slot in slots and (paintjob.form_key in fitting_keys or paintjob.is_no_paint)]


def _kept_slots(item: Item, fitting: Sequence[Paintjob]) -> set[str]:
    """Of two slots that change the same material, the one whose changes its author made fit, else the one with more paintjobs on the item."""
    changed: dict[str, set[Material]] = {}
    authored: set[str] = set()
    for paintjob in fitting:
        replaced = {swap.original for swap in effect(paintjob, item).replacements}
        changed.setdefault(paintjob.slot, set()).update(replaced)
        if replaced and fits_by_author(paintjob, item):
            authored.add(paintjob.slot)
    count = Counter(paintjob.slot for paintjob in fitting)
    kept: set[str] = set()
    taken: set[Material] = set()
    for slot in sorted(changed, key=lambda slot: (slot not in authored, -count[slot])):
        if not changed[slot] & taken:
            kept.add(slot)
            taken |= changed[slot]
    return kept


def fits(paintjob: Paintjob, item: Item) -> bool:
    return fits_by_author(paintjob, item) or any(swap.original in item.materials for swap in paintjob.swaps)


def fits_by_author(paintjob: Paintjob, item: Item) -> bool:
    return paintjob.slot in item.slots and paintjob.target_keywords <= item.keywords


def choose(item: Item, fitting: Iterable[Paintjob]) -> frozenset[str]:
    """One paintjob per effect on the item; then each that another on its slot does more than goes. A slot where none left changes how
    the item looks goes, with its "no paint"."""
    by_effect: dict[Effect, Paintjob] = {}
    for paintjob in fitting:
        its_effect = effect(paintjob, item)
        held = by_effect.get(its_effect)
        if held is None or (paintjob.is_no_paint and not held.is_no_paint):
            by_effect[its_effect] = paintjob
    kept = {
        its_effect: paintjob for its_effect, paintjob in by_effect.items()
        if its_effect.clears or not any(_does_more(other, its_effect, paintjob.slot, by_effect) for other in by_effect)}
    painted = {paintjob.slot for its_effect, paintjob in kept.items() if not its_effect.clears}
    return frozenset(paintjob.form_key for paintjob in kept.values() if paintjob.slot in painted)


def effect(paintjob: Paintjob, item: Item) -> Effect:
    replacements, removals = (
        swaps if not item.materials else frozenset(swap for swap in swaps if swap.original in item.materials)
        for swaps in (paintjob.swaps, paintjob.removals))
    does_nothing = not (replacements or removals or paintjob.remap or paintjob.other_effects)
    return Effect(replacements, removals, paintjob.remap, paintjob.other_effects, paintjob.slot if does_nothing else None)


def _does_more(other: Effect, than: Effect, slot: str, by_effect: Mapping[Effect, Paintjob]) -> bool:
    return (
        by_effect[other].slot == slot and other.removals == than.removals and other.remap == than.remap and other.other_effects == than.other_effects
        and other.replacements > than.replacements)
