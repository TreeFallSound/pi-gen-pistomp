# Hotfixes

How to ship one fix without releasing everything else on main. This is for packages that own their Debian packaging: pi-stomp and pistomp-recovery.

1. **Fix main first**, with a normal PR.
2. **Create a release branch from the commit pedals are running.** Open the package's latest stable release on this repo's Releases page and download its inputs.json. The upstream sha in it is that commit. To fix testers only, start from their pre-release instead.
3. **Open a PR into the release branch.** Cherry-pick the fix. Then, as the last commit, add a version with the package's release tool. The text in quotes is the changelog note players will read:
   ```bash
   # pi-stomp: 3.4.2-0 becomes 3.4.2-1
   uv run --no-project tools/release.py revision "Fixed the tuner freezing."

   # pistomp-recovery: 0.1.0-41 becomes 0.1.0-42
   uv run --no-project tools/release.py cut "Fixed updates failing."
   ```
   Testers-only fixes are different: see below.
4. **Publish it.** In this repo, open a PR that changes the branch in `debpkgs/<pkg>/source` from main to the release branch. The plan check must list your version as a release. Merge, and wait for the packages workflow to finish.
5. **Revert that PR.** Until you do, nothing new on the package's main is published.
6. **Copy the changelog entry back to main.** In the package's repo, on a new branch from main, run `release.py port origin/<release branch>` and open a PR. Never do this before step 4 has published: everything on main could ship as the hotfix.
7. **Cut a new pre-release from main right away**, after a stable hotfix. Only that gives testers both the fix and the features they were testing.

## Testers only

In step 3, use `cut --pre`. Recovery takes a note, as above; pi-stomp takes the version being tested, such as 3.4.3. For pi-stomp, also run `release.py tag` on the merged release branch and push the tag. Skip step 7.
