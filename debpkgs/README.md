# debpkgs/ — custom .deb packages

Each subdirectory holds a `build.sh` and a `debian/` tree for building an
arm64 `.deb`. See `docs/package-template/build.sh` for the contract.

CI (`.github/workflows/packages.yml`) discovers every subdirectory, builds the
ones whose inputs changed, and publishes them to the apt channels described in
`docs/OTA.md`. Build one locally with `./build-package-docker.sh <pkg>`; the
result lands in `overrides/` and the next image build prefers it.

## Adding a new package

1. `mkdir debpkgs/<pkg-name>`
2. Copy `docs/package-template/build.sh` and adapt it
3. Create the `debian/` files, including a `changelog` — its top version is
   what the merge releases
4. Add upstream URL / ref variables to `../config.sh`
5. Add the package to `stage2/05-pistomp/02-run.sh` if the image should ship it
