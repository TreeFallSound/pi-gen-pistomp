# Hotfixes

Ship one fix without releasing what is queued on `main`. For packages that own their `debian/`: `pi-stomp` and `pistomp-recovery`.

1. **Fix `main` first**, with a normal PR.
2. **Branch from what pedals run.** `<version>` is the current stable release, or the `~pre` one to fix testers only (`~` becomes `_`).
   ```bash
   gh release download "debpkg/<pkg>/<version>" -R TreeFallSound/pi-gen-pistomp -p '*.inputs.json' -O - | jq -r .inputs.upstream.sha
   git push origin <sha>:refs/heads/release/<name>
   ```
3. **PR into `release/<name>`** with the fix (`git cherry-pick -x`), then the version as the last commit:

   | `tools/release.py` | Result |
   | --- | --- |
   | pi-stomp: `revision "What was fixed."` | `3.4.2-0` → `3.4.2-1`, every pedal |
   | recovery: `cut "What was fixed."` | `0.1.0-41` → `0.1.0-42`, every pedal |
   | pi-stomp: `cut --pre 3.4.3`; recovery: `cut --pre "What was fixed."` | next `~pre`, testers |

   After a pi-stomp `cut`, run `release.py tag` on the merged branch and push the tag.
4. **Publish.** Here, open a PR that sets `branch = release/<name>` in `debpkgs/<pkg>/source`. Its `plan` must say `release` and your version. Merge, and wait for the `packages` run to finish.
5. **Revert that PR.** Until you do, nothing merged to the package's `main` is published.
6. **Port the changelog.** In the package's repo, on a branch from `main`, run `release.py port origin/release/<name>` and open a PR.
7. **Cut a new `~pre` from `main` right away**, after a stable hotfix. Until then, pi-stomp testers lack the fix, and recovery testers get the hotfix in place of their `42~pre`.

**Never port before step 4 has published.** If the ported version lands on top of `main`'s changelog, everything on `main` ships under it.
