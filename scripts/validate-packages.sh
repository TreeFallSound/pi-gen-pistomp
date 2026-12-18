#!/usr/bin/env bash
# PR-time validation of the debpkg/CI contract.
#
# Catches the landmines that otherwise surface 20 minutes into an image build,
# or after a merge has already published something wrong:
#
#   1. A package listed in stage2/05-pistomp/02-run.sh's `apt-get install`
#      block is not built by any debpkgs/<pkg>/ — the image's `apt-get
#      install` hard-fails (the rpi-preseed landmine).
#   2. A PR changes a debpkgs/<pkg>/debian/changelog version to one that does
#      not sort higher. Changing a package WITHOUT a bump is fine: main goes to
#      trixie-unstable on its own, and a bump is the decision to release.
#   3. A PR changes what the RT kernel builds from (rt-kernel/**, or the
#      KERNEL_VERSION / KERNEL_LOCALVERSION / LINUX_RPI_COMMIT pins in
#      config.sh) without bumping KERNEL_DEB_VERSION — build-kernel.yml
#      skips the build when that version is already published, so the image
#      would keep shipping the previous kernel.
#   4. A debpkgs/<pkg>/debian/control carries a Version: field. It is never
#      read (the version comes from debian/changelog) and drifts:
#      pistomp-bluetooth's said ~pre1 long after ~pre2 shipped.
#   5. scripts/channels.py cannot hash a package's inputs: a package names two
#      upstream repos, or its build dependencies form a cycle or a chain
#      deeper than packages.yml's build layers.
#
# Exits non-zero if any check failed; all failures are reported together
# so a PR shows every problem in one pass, not just the first.
#
# Local usage: ./scripts/validate-packages.sh   (defaults base ref to main)
# CI usage:    invoked by .github/workflows/validate-packages.yml
#              ($GITHUB_BASE_REF drives the base comparison for PR events).
set -u

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
cd "${ROOT_DIR}" || exit 1

INSTALL_LIST="${ROOT_DIR}/stage2/05-pistomp/02-run.sh"
DEBPKGS_DIR="${ROOT_DIR}/debpkgs"

# Names in stage2/05-pistomp/02-run.sh's apt install lines that no
# debpkgs/*/debian/control builds under that name:
#   lg — a Provides: of lg-pistomp.
#   jack-example-tools — Trixie-apt, not a custom deb.
ALLOWLIST="lg jack-example-tools"

# Resolve the base ref for the diff comparison. GITHUB_BASE_REF is set in
# pull_request events (e.g. "main"); falling back to origin/main covers
# local invocation and workflow_dispatch.
BASE_REF="${GITHUB_BASE_REF:-main}"
if ! git rev-parse --verify "refs/remotes/origin/${BASE_REF}" >/dev/null 2>&1 \
   && git rev-parse --verify "refs/heads/${BASE_REF}" >/dev/null 2>&1; then
    # Allow local invocation where only the local branch exists.
    BASE_REF_FOR_DIFF="${BASE_REF}"
else
    BASE_REF_FOR_DIFF="origin/${BASE_REF}"
fi

# dch-style changelog parse: prefer dpkg-parsechangelog (dpkg-dev) when
# available, fall back to a sed parser of the first line. The first line
# of a Debian changelog is `package (version) suite; urgency=...`, so the
# sed parser is unambiguous and works on macOS where dpkg-dev isn't
# installed by default.
get_changelog_version() {
    local changelog="$1"
    if command -v dpkg-parsechangelog >/dev/null 2>&1; then
        dpkg-parsechangelog --show-field Version --file "${changelog}" 2>/dev/null
    else
        sed -n '1s/^[^(]*(\([^)]*\)).*/\1/p' "${changelog}" 2>/dev/null
    fi
}

# debian/changelog is the only version source, matching build-package.yml — the
# dpkg-deb packages included; their control has no Version: field (Check 6).
get_pkg_version() {
    local pkg_dir="$1"
    local changelog="${pkg_dir}/debian/changelog"

    if [ -f "${changelog}" ]; then
        get_changelog_version "${changelog}"
    else
        return 0   # empty — caller treats as "no version found"
    fi
}

# Read debian/changelog for a package at the base revision. A base entry that
# is a gitlink is read through its pinned commit in the submodule repo checked
# out at HEAD (fetching the base pin if it is not local yet).
# Returns 0 on success, 1 when the package did not exist at base, 2 when the
# base entry exists but its changelog could not be read.
read_base_changelog() {
    local pkg="$1" cl entry mode sha sub
    if cl="$(git show "${BASE_REF_FOR_DIFF}:debpkgs/${pkg}/debian/changelog" 2>/dev/null)"; then
        printf '%s' "${cl}"
        return 0
    fi
    entry="$(git ls-tree "${BASE_REF_FOR_DIFF}" -- "debpkgs/${pkg}" 2>/dev/null | head -1)"
    mode="$(printf '%s' "${entry}" | awk '{print $1}')"
    sha="$(printf '%s' "${entry}" | awk '{print $3}')"
    [ "${mode}" = "160000" ] || return 1
    sub="${DEBPKGS_DIR}/${pkg}"
    [ -e "${sub}/.git" ] || return 2
    if ! git -C "${sub}" cat-file -e "${sha}^{commit}" 2>/dev/null; then
        git -C "${sub}" fetch --depth 1 origin "${sha}" >/dev/null 2>&1 || true
    fi
    git -C "${sub}" cat-file -e "${sha}^{commit}" 2>/dev/null || return 2
    git -C "${sub}" show "${sha}:debian/changelog" 2>/dev/null || return 2
}

allowlisted() {
    local pkg="$1"
    case " ${ALLOWLIST} " in
        *" ${pkg} "*) return 0 ;;
        *) return 1 ;;
    esac
}

# ---------------------------------------------------------------------------
# Check 1 — every package in 02-run.sh's apt install lines has a workflow
# ---------------------------------------------------------------------------

echo "==> Check 1: every apt-installed package is built by a debpkgs/<pkg>/"

check1_fail=0

# Package names from 02-run.sh: the PISTOMP_PACKAGES="..." block (one name
# per line) plus every literal `apt-get install -y ...`. Handles flag tokens,
# version constraints and backslash continuation; only matches valid Debian
# package name characters.
installed_pkgs="$(
    awk '
        /^[[:space:]]*PISTOMP_PACKAGES="/ { in_list = 1; next }
        in_list && /^"/                   { in_list = 0; next }
        in_list {
            t = $1
            if (t ~ /^[a-z][a-z0-9.+_-]+$/) print t
        }
    ' "${INSTALL_LIST}"
    awk '
        /^[[:space:]]*apt-get[[:space:]]+install/ {
            sub(/^[[:space:]]*apt-get[[:space:]]+install[[:space:]]*/, "")
            in_block = 1
        }
        in_block {
            line = $0
            cont = (line ~ /\\[[:space:]]*$/)
            sub(/\\[[:space:]]*$/, "", line)
            n = split(line, toks, /[[:space:]]+/)
            for (i = 1; i <= n; i++) {
                t = toks[i]
                if (t == "") continue
                if (substr(t, 1, 1) == "-") continue
                sub(/[=<>!~].*/, "", t)
                if (t ~ /^[a-z][a-z0-9.+_-]+$/) print t
            }
            if (!cont) in_block = 0
        }
    ' "${INSTALL_LIST}" | sort -u
)"

if [ -z "${installed_pkgs}" ]; then
    echo "  FAIL  could not parse any package names from ${INSTALL_LIST}"
    check1_fail=1
fi

while IFS= read -r pkg; do
    [ -z "${pkg}" ] && continue
    if allowlisted "${pkg}"; then
        echo "  SKIP  ${pkg} (allowlisted: not a custom deb)"
        continue
    fi
    if grep -qx "Package: ${pkg}" "${DEBPKGS_DIR}"/*/debian/control 2>/dev/null; then
        echo "  OK    ${pkg} is built by debpkgs/"
    else
        echo "  FAIL  ${pkg} is in ${INSTALL_LIST#${ROOT_DIR}/} install list but no debpkgs/*/debian/control builds it"
        check1_fail=1
    fi
done <<< "${installed_pkgs}"

# ---------------------------------------------------------------------------
# Check 2 — every debpkgs/<pkg>/** touched in the PR had its changelog bumped
# ---------------------------------------------------------------------------

echo ""
echo "==> Check 2: a changed debian/changelog version sorts higher (vs ${BASE_REF_FOR_DIFF})"

check2_fail=0

if ! git rev-parse --verify "${BASE_REF_FOR_DIFF}" >/dev/null 2>&1; then
    echo "  SKIP  base ref ${BASE_REF_FOR_DIFF} not resolvable (shallow clone; run with fetch-depth: 0 in CI)"
else
    # debpkgs/<pkg>/debian/<pkg>/ is regenerated staging, not source — no bump.
    # A gitlink change shows up as the bare path debpkgs/<pkg>, a changed file
    # as debpkgs/<pkg>/...; both extract the package name.
    changed_pkg_dirs="$(
        git diff --name-only "${BASE_REF_FOR_DIFF}...HEAD" -- 'debpkgs/' \
            | awk -F/ '!(NF>4 && $3=="debian" && $4==$2) && NF>=2 && $1=="debpkgs" { print $2 }' \
            | sort -u \
            | while read -r pkg; do
                # Only directories and gitlinks are packages; skip files such
                # as debpkgs/README.md that live directly under debpkgs/.
                # Read the entry type from the tree, not with cat-file: a
                # gitlink's commit lives in the submodule's object store, so
                # `git cat-file -t HEAD:debpkgs/<pkg>` fails on it.
                case "$(git ls-tree HEAD "debpkgs/${pkg}" 2>/dev/null | awk '{print $2}') $(git ls-tree "${BASE_REF_FOR_DIFF}" "debpkgs/${pkg}" 2>/dev/null | awk '{print $2}')" in
                    *tree*|*commit*) printf '%s\n' "${pkg}" ;;
                esac
            done
    )"
    if [ -z "${changed_pkg_dirs}" ]; then
        echo "  OK    no debpkgs/<pkg>/ directories modified in PR"
    fi
    while IFS= read -r pkg; do
        [ -z "${pkg}" ] && continue
        pkg_dir="${DEBPKGS_DIR}/${pkg}"
        if [ ! -d "${pkg_dir}" ]; then
            # Was deleted in the PR; nothing to bump.
            echo "  SKIP  debpkgs/${pkg}/ removed in PR (no version to bump)"
            continue
        fi

        head_ver="$(get_pkg_version "${pkg_dir}")"
        if [ -z "${head_ver}" ]; then
            echo "  FAIL  debpkgs/${pkg}/ could not read version from HEAD (no debian/changelog and no Version: in debian/control)"
            check2_fail=1
            continue
        fi

        base_cl="$(read_base_changelog "${pkg}")"
        base_rc=$?
        if [ "${base_rc}" -eq 2 ]; then
            base_sha="$(git ls-tree "${BASE_REF_FOR_DIFF}" -- "debpkgs/${pkg}" 2>/dev/null | awk '{print $3; exit}')"
            echo "  FAIL  debpkgs/${pkg}/ is a submodule at base but its changelog at ${base_sha} could not be read"
            echo "        fetch the pin in the submodule repo: git -C debpkgs/${pkg} fetch origin ${base_sha}"
            check2_fail=1
            continue
        fi
        base_ver="$(
            # Read the base changelog once into a variable; both the
            # dpkg-parsechangelog and sed fallback paths need it, and stdin
            # can only be consumed once.
            cl="${base_cl}"
            if [ -z "${cl}" ]; then
                :
            elif command -v dpkg-parsechangelog >/dev/null 2>&1; then
                # --file - reads from stdin (the bare '-' form is rejected).
                # dpkg-parsechangelog may exit non-zero on a changelog snippet
                # missing its trailer (e.g. head of file via git show doesn't
                # include the closing line); fall back to the sed parser, which
                # only needs the first line where the version lives.
                v=$(printf '%s' "${cl}" | dpkg-parsechangelog --file - --show-field Version 2>/dev/null) \
                    && [ -n "${v}" ] && printf '%s' "${v}" \
                    || printf '%s\n' "${cl}" | sed -n '1s/^[^(]*(\([^)]*\)).*/\1/p'
            else
                printf '%s\n' "${cl}" | sed -n '1s/^[^(]*(\([^)]*\)).*/\1/p'
            fi
        )"
        if [ -z "${base_ver}" ]; then
            base_control_ver="$(git show "${BASE_REF_FOR_DIFF}:debpkgs/${pkg}/debian/control" 2>/dev/null | awk '/^Version:/ {print $2; exit}')"
            base_ver="${base_control_ver}"
        fi

        if [ -z "${base_ver}" ]; then
            # New package in this PR — there's no prior version to compare against.
            # Check 3 will verify the workflow is added; here we just confirm a
            # version exists on HEAD (already checked above).
            echo "  OK    debpkgs/${pkg}/ is new in this PR (HEAD version ${head_ver})"
            continue
        fi

        if [ "${head_ver}" = "${base_ver}" ]; then
            echo "  OK    debpkgs/${pkg}/ changed without a bump (${head_ver}): trixie-unstable only"
        elif command -v dpkg >/dev/null 2>&1 \
             && ! dpkg --compare-versions "${head_ver}" gt "${base_ver}"; then
            # A downgrade would be released after merge as a version apt never
            # offers a device that already has the higher one.
            echo "  FAIL  debpkgs/${pkg}/ version went backwards: ${base_ver} → ${head_ver} (must sort greater)"
            check2_fail=1
        else
            echo "  OK    debpkgs/${pkg}/ bumped ${base_ver} → ${head_ver} (released on merge)"
        fi
    done <<< "${changed_pkg_dirs}"
fi

# ---------------------------------------------------------------------------
# Check 3 — kernel-affecting changes bump KERNEL_DEB_VERSION
# ---------------------------------------------------------------------------

echo ""
echo "==> Check 3: rt-kernel/ or kernel pin changes bump KERNEL_DEB_VERSION (vs ${BASE_REF_FOR_DIFF})"

check3_fail=0

# Read a scalar assignment out of a config.sh text blob — the base revision
# comes from `git show`, and sourcing arbitrary revisions is a foot-gun.
config_var() {
    local text="$1" name="$2"
    printf '%s\n' "${text}" \
        | sed -n "s/^[[:space:]]*${name}=\"\([^\"]*\)\".*/\1/p;s/^[[:space:]]*${name}=\([^\"[:space:]#]*\).*/\1/p" \
        | head -1
}

if ! git rev-parse --verify "${BASE_REF_FOR_DIFF}" >/dev/null 2>&1; then
    echo "  SKIP  base ref ${BASE_REF_FOR_DIFF} not resolvable"
else
    head_config="$(cat "${ROOT_DIR}/config.sh" 2>/dev/null)"
    base_config="$(git show "${BASE_REF_FOR_DIFF}:config.sh" 2>/dev/null)" || base_config=""

    if [ -z "${base_config}" ]; then
        echo "  SKIP  config.sh not present on ${BASE_REF_FOR_DIFF}"
    else
        kernel_changed=0
        reasons=""

        # rt-kernel/** changes the built artifact without touching any version.
        if [ -n "$(git diff --name-only "${BASE_REF_FOR_DIFF}...HEAD" -- 'rt-kernel/')" ]; then
            kernel_changed=1
            reasons="${reasons}${reasons:+, }rt-kernel/ modified"
        fi

        # By value, not "was config.sh touched" — it changes on nearly every PR,
        # and false failures would train people to ignore this check.
        for var in KERNEL_VERSION KERNEL_LOCALVERSION LINUX_RPI_COMMIT; do
            h="$(config_var "${head_config}" "${var}")"
            b="$(config_var "${base_config}" "${var}")"
            if [ "${h}" != "${b}" ]; then
                kernel_changed=1
                reasons="${reasons}${reasons:+, }${var} ${b} → ${h}"
            fi
        done

        head_kver="$(config_var "${head_config}" KERNEL_DEB_VERSION)"
        base_kver="$(config_var "${base_config}" KERNEL_DEB_VERSION)"

        if [ "${kernel_changed}" -eq 0 ]; then
            echo "  OK    no kernel-affecting changes in PR"
        elif [ -z "${head_kver}" ]; then
            echo "  FAIL  could not read KERNEL_DEB_VERSION from config.sh"
            check3_fail=1
        elif [ "${head_kver}" = "${base_kver}" ]; then
            # Only suggest a next revision when the version ends in -<digits>.
            if [[ "${head_kver}" =~ ^(.*)-([0-9]+)$ ]]; then
                suggestion="${BASH_REMATCH[1]}-$(( BASH_REMATCH[2] + 1 ))"
            else
                suggestion="${head_kver}-2"
            fi
            echo "  FAIL  kernel changed (${reasons}) but KERNEL_DEB_VERSION is still ${head_kver}"
            echo "        build-kernel.yml skips the build when kernel/${head_kver} is already"
            echo "        published, so the image would keep shipping the old kernel."
            echo "        Bump the revision in config.sh (e.g. ${suggestion})."
            check3_fail=1
        elif command -v dpkg >/dev/null 2>&1 \
             && ! dpkg --compare-versions "${head_kver}" gt "${base_kver}"; then
            echo "  FAIL  KERNEL_DEB_VERSION went backwards: ${base_kver} → ${head_kver} (must sort greater)"
            check3_fail=1
        else
            echo "  OK    kernel changed (${reasons}); KERNEL_DEB_VERSION bumped ${base_kver} → ${head_kver}"
        fi
    fi
fi

# ---------------------------------------------------------------------------
# Check 4 — no debian/control carries a Version: field
# ---------------------------------------------------------------------------

echo ""
echo "==> Check 4: debian/changelog is the only version source (no Version: in debian/control)"

check4_fail=0

for control in "${DEBPKGS_DIR}"/*/debian/control; do
    [ -f "${control}" ] || continue
    if grep -q '^Version:' "${control}"; then
        pkg="$(basename "$(dirname "$(dirname "${control}")")")"
        echo "  FAIL  debpkgs/${pkg}/debian/control carries a Version: field"
        echo "        Remove it — stage_control writes it from debian/changelog."
        check4_fail=1
    fi
done

if [ "${check4_fail}" -eq 0 ]; then
    echo "  OK    no debian/control carries a Version: field"
fi

# ---------------------------------------------------------------------------
# Check 5 — every package's inputs can be hashed
# ---------------------------------------------------------------------------

echo ""
echo "==> Check 5: scripts/channels.py can hash every package's inputs"

check5_fail=0
if out="$(python3 "${SCRIPT_DIR}/channels.py" inputs --offline 2>&1 >/dev/null)"; then
    echo "  OK    input records and build layers resolve"
else
    echo "  FAIL  ${out}"
    check5_fail=1
fi

# ---------------------------------------------------------------------------
# Summary
# ---------------------------------------------------------------------------

echo ""
total_fail=$(( check1_fail + check2_fail + check3_fail + check4_fail + check5_fail ))
if [ "${total_fail}" -eq 0 ]; then
    echo "==> All checks passed."
    exit 0
fi

echo "==> ${total_fail} check(s) failed. Resolve each above before merging."
exit 1
