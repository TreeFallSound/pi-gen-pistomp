# Releasing

Packages and images are released separately. A package release updates existing pedals; an image release is what new cards are flashed with.

## Releasing a package

```bash
./scripts/bump-version.sh <pkg> "What changed."          # 1.2-3 → 1.2-4, to every pedal
./scripts/bump-version.sh --pre <pkg> "What changed."    # 1.2-3 → 1.2-4~pre1, to testers
```

Merge the bump to `main`. The `packages` workflow builds it, publishes the GitHub Release `debpkg/<pkg>/<version>` and updates the apt repo. A plain bump of a `~pre` version promotes it.

Merging a change without a bump is normal. It goes to `trixie-unstable` and waits. The pinned "Pending promotion" issue lists everything that is waiting.

A package that is a submodule is released from its own repo:

- **`pi-stomp`**: cut the version there (its `docs/releasing.md`). Then pin the tag here, in a PR of its own: `./scripts/update-submodules.sh debpkgs/pi-stomp vX.Y.Z`. Merging that PR releases it.
- **`pistomp-recovery`**: `bump-version.sh` edits the changelog inside the submodule and prints the two commits to make. Push the submodule commit first.

The daily `chore/update-submodules` PR normally publishes only snapshots. If its title starts with `Release`, merging it is a release.

## Releasing an image

1. Wait for the `packages` run of the last merge to finish. The image installs from the published apt repo.
2. Write the notes in a file. They become the GitHub Release page.
3. Tag and push:

```bash
git tag -a --cleanup=verbatim release/3.4.0 -F notes.md
git push origin release/3.4.0
```

`build-image.yml` does the rest: it builds the image, creates the Release, and updates the Raspberry Pi Imager manifest. Do not create the Release by hand.

- `--cleanup=verbatim` keeps Markdown headings, which git otherwise strips as comments.
- The tag must be annotated. Without a message the release job stops.
- Do not put a `v` in the version. It becomes the file name and the manifest name.
- To fix the notes before the build ends, cut the tag again with `-f` and force-push it. Afterwards, use `gh release edit <tag> --notes-file <file>`.

To try a build without releasing, run `build-image` by hand from the Actions tab. It produces a workflow artifact only.

### Tracks

The tag's suffix picks the track:

| Suffix | Track | Packages from | GitHub Release | Imager manifest |
| --- | --- | --- | --- | --- |
| none | stable | `trixie` | normal | `pistomp-stable.json` |
| `-rc<N>` | rc | `trixie` | prerelease | `pistomp-rc.json` |
| `-pre<N>`, `-testing<N>`, `-beta<N>`, `-alpha<N>` | testing | `trixie` + `trixie-testing` | prerelease | `pistomp-testing.json` |

An rc uses the same suite as the stable release, so it tests the image build itself. A testing image carries `~` packages, and its pedals keep following `trixie-testing`.

**Promote by tagging the same commit again.** CI rebuilds from the stable suite, so no `~` package can get in. The rebuild installs different package versions from the testing image you tried: if a package was what you were testing, promote it and test again. Never rename or re-upload a testing image as stable.

### Imager manifests

The manifests are at `https://treefallsound.github.io/pi-gen-pistomp/imager/`: one per track, and one `pistomp-<version>.json` per release. `pistomp.json` is an old address that mirrors stable. Never delete it, because people still have it set in Imager.
