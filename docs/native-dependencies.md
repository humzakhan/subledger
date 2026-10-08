# Native PDF rendering prerequisites

WeasyPrint's Python wheels still need Pango, HarfBuzz, Fontconfig, and fonts; see
the [official installation guide](https://doc.courtbouillon.org/weasyprint/stable/first_steps.html#installation).
The Python lockfile does not install OS libraries. No renderer has been imported
or executed during bootstrap because of the account's isolation restriction.

## Normal local development machine

Use the renderer's platform instructions. On a compatible Ubuntu system where
system installation is authorized, the documented library packages are
`libpango-1.0-0`, `libpangoft2-1.0-0`, `libharfbuzz0b`, and `libharfbuzz-subset0`.
Also install a licensed font family such as `fonts-dejavu-core`. Package names and
versions vary across operating systems. No new root access is granted by this
repository, and these commands are not permission to execute workloads.

## This coding host: user-local extraction

This host is Ubuntu 26.04 amd64. Its sudo policy rejected system package
installation. An APT simulation identified eight missing library/data packages;
DejaVu fonts and other dependencies were already installed. APT downloaded the
packages, and `dpkg-deb --extract` unpacked them inside the ignored development
environment. No system package database, services, or root privileges changed.

| Package | Extracted version |
| --- | --- |
| libdatrie1 | 0.2.14-1 |
| libgraphite2-3 | 1.3.14-11ubuntu1.1 |
| libharfbuzz0b | 12.3.2-2 |
| libharfbuzz-subset0 | 12.3.2-2 |
| libthai-data | 0.1.30-1 |
| libthai0 | 0.1.30-1 |
| libpango-1.0-0 | 1.57.0-1 |
| libpangoft2-1.0-0 | 1.57.0-1 |

The exact archive SHA-256 values are tracked in
[native-packages.sha256](native-packages.sha256). A recreated setup must verify
those checksums before extraction. This snapshot complements APT authenticity
checking; future security updates need an intentional version/hash refresh.

The host-specific recipe below is for the same Ubuntu release/architecture only.
Recheck dependencies and package availability before recreating it; it is not a
portable native lock. Do not run it against a private-data runtime during offline
processing. From the repository root:

```sh
(
  set -eu
  mkdir -p .venv/native/downloads .venv/native/root
  cd .venv/native/downloads || exit 1
  apt-get download libdatrie1=0.2.14-1 libgraphite2-3=1.3.14-11ubuntu1.1 \
    libharfbuzz0b=12.3.2-2 libharfbuzz-subset0=12.3.2-2 \
    libthai-data=0.1.30-1 libthai0=0.1.30-1 \
    libpango-1.0-0=1.57.0-1 libpangoft2-1.0-0=1.57.0-1
  sha256sum --check ../../../docs/native-packages.sha256
  while read -r checksum archive; do
    dpkg-deb --extract "$archive" ../root
  done < ../../../docs/native-packages.sha256
)
```

The completed bootstrap also recorded archive metadata and hashes in the ignored
`.venv/native/manifest.json`. Recreated installations should retain an acquisition
record and verify expected library/data files; do not treat extraction alone as
successful runtime validation.

This checkout also has an ignored `.venv/native/env.sh` containing:

```sh
FINLAB_NATIVE_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)/root" || return 1
export LD_LIBRARY_PATH="$FINLAB_NATIVE_ROOT/usr/lib/x86_64-linux-gnu${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export LIBTHAI_DICTDIR="$FINLAB_NATIVE_ROOT/usr/share/libthai"
unset FINLAB_NATIVE_ROOT
```

The helper is for Bash and derives the native root from its own file location.
From the repository root, `source .venv/native/env.sh` sets the paths for the
current shell. A fresh checkout can recreate that Bash file in `.venv/native/`.
No automatic environment loading or global shell change is configured.
Recreating/deleting `.venv` may remove these artifacts. Do not put native archives
or absolute host paths in Git. Close that shell to discard its loader environment.
While set, `LD_LIBRARY_PATH` gives these extracted libraries precedence over later
system-installed versions; remove the custom loader environment when switching
to an independently provisioned or updated native stack.

User-local extraction is a bootstrap workaround, not a system package installation
or proof that all native runtime dependencies load. Future approved isolated
renderer checks must use this shell environment (or an independently provisioned
runner environment) and verify actual imports/rendering on fictional input.

## Primary sources

Checked 2026-10-08. [APT download](https://manpages.ubuntu.com/manpages/resolute/man8/apt-get.8.html)
retrieves binary archives with its normal authenticity checks;
[dpkg-deb extraction](https://manpages.debian.org/testing/dpkg/dpkg-deb.1.en.html)
unpacks files without configuring a system package. LibThai's
[dictionary loader](https://github.com/tlwg/libthai/blob/master/src/thbrk/brk-common.c)
supports the `LIBTHAI_DICTDIR` environment variable. The loader-path setup and
manual extraction strategy here are repository environment choices, not a promise
of support from the renderer project.
