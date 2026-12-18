# debpkgs/ — custom .deb packages

Each `debpkgs/<pkg>` entry holds a `debian/` tree for building an arm64
`.deb`. A standard Debian source tree builds without a `build.sh`; custom
builds (or packages fetching upstream from `config.sh`) supply one (template in
`docs/package-template/build.sh`). The entry may be an ordinary directory or a
git submodule: a dependency repo can own both source and packaging at
`debpkgs/<pkg>`, or keep packaging here and pin its source at
`debpkgs/<pkg>/src`. See `docs/package-submodules.md`.

CI (`.github/workflows/packages.yml`) discovers every `debpkgs/<pkg>` entry,
builds the ones whose inputs changed, and publishes them to the apt channels
described in `docs/OTA.md`. Build one locally with
`./build-package-docker.sh <pkg>`; the result lands in `overrides/` and the
next image build prefers it.

## Adding a new package

1. `mkdir debpkgs/<pkg-name>` (or check out a submodule there)
2. Add the `debian/` files, including a `changelog` — its top version is what
   the merge releases
3. If the build is not a standard Debian source tree, copy
   `docs/package-template/build.sh` and adapt it
4. For `config.sh`-fetched sources, add upstream URL / ref variables to
   `../config.sh`; otherwise pin the source with a gitlink at
   `debpkgs/<pkg>/src`
5. Add the package to `stage2/05-pistomp/02-run.sh` if the image should ship it
