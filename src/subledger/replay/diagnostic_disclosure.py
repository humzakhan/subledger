"""Joint disclosure check of counts over the same test rows (SPEC-016 section 1.13).

A reader knows which combinations of the published groups are empty. The rows of one
combination form one unknown, and every published count is a sum of unknowns. A set of rows is
derivable when it is a linear combination of published groups. A vector that is orthogonal to
every published group, drawn over a large prime field, is zero on exactly those sets except
with negligible probability. So a release is checked by a search for one to four rows on which
that vector is zero and was not before.
"""

from collections import Counter, defaultdict
from collections.abc import Iterator, Sequence
from hashlib import sha256

__all__ = ["Disclosure", "Group"]

type Group = frozenset[int]  # positions of test rows
type _Part = tuple[int, int, int, tuple[int, ...]]  # rows, value after, value before, unknowns

_LARGEST = 4  # the largest small count
_PRIME = 2**127 - 1
_MOST_PAIRS = 3_000_000  # beyond this the search does not finish in reasonable memory


def _free(column: int) -> int:
    return int.from_bytes(sha256(str(column).encode()).digest(), "big") % _PRIME


def _orthogonal(groups: Sequence[Sequence[int]], width: int) -> list[int]:
    """A generic vector that sums to zero over every group."""
    pivots: dict[int, dict[int, int]] = {}
    for group in groups:
        row = dict.fromkeys(group, 1)
        while row:
            first = min(row)
            if first not in pivots:
                inverse = pow(row[first], -1, _PRIME)
                pivots[first] = {column: v * inverse % _PRIME for column, v in row.items()}
                break
            factor = row[first]
            for column, value in pivots[first].items():
                left = (row.get(column, 0) - factor * value) % _PRIME
                if left:
                    row[column] = left
                else:
                    row.pop(column, None)
    vector = [0] * width
    for column in reversed(range(width)):
        pivot = pivots.get(column)
        vector[column] = (
            _free(column)
            if pivot is None
            else -sum(v * vector[other] for other, v in pivot.items() if other != column) % _PRIME
        )
    return vector


def _pairs(singles: Sequence[_Part]) -> Iterator[_Part]:
    for place, (rows, after, before, atoms) in enumerate(singles):
        for other_rows, other_after, other_before, other in singles[place + 1 :]:
            if rows + other_rows <= _LARGEST:
                yield (
                    rows + other_rows,
                    (after + other_after) % _PRIME,
                    (before + other_before) % _PRIME,
                    atoms + other,
                )


def _finds(singles: Sequence[_Part]) -> bool | None:
    """Whether some small union of unknowns is derivable now and was not before.

    None means that the search is too large to finish.

    A union of at most four unknowns splits into two parts of at most two, so the parts are
    matched by their value.
    """
    sizes = Counter(part[0] for part in singles)
    count = sum(
        sizes[first] * sizes[second]
        for first in sizes
        for second in sizes
        if first + second <= _LARGEST
    )
    if count // 2 > _MOST_PAIRS:
        return None
    seen: defaultdict[int, list[_Part]] = defaultdict(list)
    seen[0].append((0, 0, 0, ()))
    for parts in (singles, _pairs(singles)):
        for rows, after, before, atoms in parts:
            for other_rows, _, other_before, other in seen.get(-after % _PRIME, ()):
                if (
                    rows + other_rows <= _LARGEST
                    and (before + other_before) % _PRIME
                    and not set(atoms) & set(other)
                ):
                    return True
            # A derivable part that was derivable before adds nothing to a larger union.
            if rows < _LARGEST and (after or before):
                seen[after].append((rows, after, before, atoms))
    return False


class Disclosure:
    """Admit groups of rows while no reader can derive a new small set from them."""

    def __init__(self, total: int, readers: Sequence[Sequence[Group]]) -> None:
        universe = frozenset(range(total))
        self._readers = [[universe, *groups] for groups in readers]
        self._released: list[Group] = []
        self.too_large = False  # some release was withheld because its check could not finish

    def _learns(self, known: Sequence[Group], new: Sequence[Group]) -> bool | None:
        groups = [*known, *self._released, *new]
        member: defaultdict[int, list[int]] = defaultdict(list)
        for index, group in enumerate(groups):
            for row in group:
                member[row].append(index)
        atoms = Counter(tuple(found) for found in member.values())
        columns: list[list[int]] = [[] for _ in groups]
        sizes: list[int] = []
        for column, (indexes, size) in enumerate(sorted(atoms.items())):
            sizes.append(size)
            for index in indexes:
                columns[index].append(column)
        after = _orthogonal(columns, len(sizes))
        before = _orthogonal(columns[: len(known)], len(sizes))
        return _finds(
            [
                (size, after[column], before[column], (column,))
                for column, size in enumerate(sizes)
                if size <= _LARGEST and (after[column] or before[column])
            ]
        )

    def admit(self, *groups: Group) -> bool:
        """Record the groups of one release unless some reader learns a small set from them."""
        for known in self._readers:
            learns = self._learns(known, groups)
            self.too_large |= learns is None
            if learns is None or learns:
                return False
        self._released.extend(groups)
        return True
