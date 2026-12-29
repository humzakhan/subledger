"""The installed entry points of a group, when a package has a file that cannot be read."""

from importlib.metadata import EntryPoint, distributions, entry_points

__all__ = ["installed"]


def installed(group: str) -> tuple[list[EntryPoint], bool]:
    """The entry points of `group`, and True when a package was left out because its file of
    entry points cannot be read. The standard call fails for every group on one such file."""
    try:
        return list(entry_points(group=group)), False
    except Exception:  # noqa: BLE001 - read one package at a time instead
        found: list[EntryPoint] = []
        seen: set[str] = set()
        for dist in distributions():
            try:
                name = str(dist.metadata["Name"]).lower().replace("-", "_")
                if name not in seen:  # the first on the path is the one that is imported
                    seen.add(name)
                    found.extend(dist.entry_points.select(group=group))
            except Exception:  # noqa: BLE001, S112 - the caller is told
                continue
        return found, True
