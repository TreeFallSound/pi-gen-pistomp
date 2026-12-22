# Submodule-backed packages

`debpkgs/<pkg>` is always one package, whether it is a directory in this repo or a submodule. A submodule below it, such as `debpkgs/<pkg>/src`, is a source pin and not a package.

| Form | Layout | Where you bump the version | Example |
| --- | --- | --- | --- |
| Source in this repo | directory with source and `debian/` | here | `lcd-splash` |
| Fetched source | directory with `debian/` and `build.sh`; URL and ref in `config.sh` | here | `mod-ui` |
| Pinned source | directory with `debian/`; submodule at `src/` | here | `amidithru` |
| Fully packaged | submodule with `debian/` at its root | in that repo | `pistomp-recovery`, `pi-stomp` |

Whichever repo holds `debian/changelog` owns the version. With a pinned source, our `debian/` is copied over the upstream one: our files win, and files only upstream has stay. `src/` is special only when it is a submodule.

## Moving a pin

```bash
./scripts/update-submodules.sh debpkgs/pistomp-recovery          # tip of its tracked branch
./scripts/update-submodules.sh debpkgs/pistomp-recovery <ref>    # a branch, tag or full SHA
./scripts/update-submodules.sh --all                             # every tracked branch
```

The new pin is staged, not committed. Both build scripts run `git submodule update`, which resets a submodule to its staged pin, so checking it out by hand is not enough to test another commit.

**Moving a pin can release.** If the new commit has a new `debian/changelog` version, merging the pin releases it; otherwise merging publishes a snapshot. `update-submodules.sh` prints the releases a pin would cause. To release on purpose, pin the release tag in a PR of its own, which keeps later commits out.

An entry with `branch =` in `.gitmodules` is tracked: a daily workflow moves its pin in one rolling PR, `chore/update-submodules`. An entry without one moves only by hand. GitHub runs no checks on a PR opened with the default token, so the workflow uses the `SUBMODULE_UPDATE_TOKEN` secret when it is set.

## Converting a package

Package name, tags and channels do not change, and the merge publishes one snapshot.

- **To a pinned source:** run `git submodule add <url> debpkgs/<pkg>/src`, then remove its `config.sh` entries and its `sync_upstream` call. Delete `build.sh` if the default build is enough.
- **To fully packaged:** move `debian/`, and `build.sh` if there is one, to the root of the dependency's repo. Then replace the directory with a submodule.

## For CI and scripts

- Check out with `submodules: recursive`. In a container job, install `git` first: without it `actions/checkout` downloads a tarball with no submodules.
- Find packages with `debpkgs/*/debian/control`, never a recursive search, which would also find upstream's own `debian/`.
