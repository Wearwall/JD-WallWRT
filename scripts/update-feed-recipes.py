#!/usr/bin/env python3
"""Apply verified Athena source revisions before re-indexing the packages feed."""
import re
import sys
from pathlib import Path

# Paths refer to the OpenWrt packages feed. Dockerfile in moby/docker-v29.10.2
# requires containerd 2.4.3, runc 1.5.3 and tini 0.19.0.
RELEASES = {
    "net/tailscale": ("1.106.7", "2d94275c1370e6cf1e759fb292ba2b9907cf96de53094b9af19b12ae52abc38e"),
    "net/cloudflared": ("2026.12.2", "e3d378cd68010c3f911b9ca33b3b3ea434de21ad5b0863ed5ceecaa311247a4a"),
    "utils/docker": ("29.10.2", "484b866122bdd9a6487cba611b1dc8cd0fa1f5103555ea6fcfd313f3350b486b"),
    "utils/dockerd": ("29.10.2", "caf374d29b3436b06a77c6878d305df061aab2c5fbac493f28ca4a5b257f5e5b"),
    "utils/docker-compose": ("5.8.1", "5ed75d95a0aface6495a2aefc0a46c1fb56d0889abdf0840dc02c372a2ae7430"),
    "utils/runc": ("1.5.3", "22e3e29e93c71b9d56caa95fed66b6448dd2db282129067ead987b2003837d1a"),
    "utils/containerd": ("2.4.3", "8358a8a09b482f86dd16398503ec76841bb8ea9bc6facc3322d83a55fbd6dac4"),
    "geoip": ("202612050636", "abfb82e23d03573848fd58c2504813a95ad409abec6e2b234f287a69bae54579"),
    "geosite": ("20261219053929", "422712ea16b3ea2229601edfa58d3f00a2866960e5a9e5132477a22442be03fa"),
}
COMMITS = {"utils/docker": "57d3ebd", "utils/dockerd": "d47b472"}


def replace_one(text, pattern, value):
    matches = list(re.finditer(pattern, text, re.M))
    if len(matches) != 1:
        raise ValueError(f"Expected one match for {pattern}, found {len(matches)}")
    m = matches[0]
    return text[:m.start(1)] + value + text[m.end(1):]


def version(value):
    return tuple(int(x) for x in value.split("."))


def update(feed):
    changes = {}

    def read(name):
        return (feed / name / "Makefile").read_text()

    # Both old and current Rust recipes must build LLVM locally.
    changes["lang/rust"] = replace_one(
        read("lang/rust"), r"^\s*--set=llvm\.download-ci-llvm=(true|false)\b", "false")

    pattern = r"^PKG_VERSION:=([0-9.]+)$"
    versions = {}
    for name, (target, digest) in RELEASES.items():
        if "/" not in name:
            continue
        text = read(name)
        current = re.search(pattern, text, re.M)
        if not current:
            raise ValueError(f"Unexpected version format for {name}")
        versions[name] = version(current[1])

    # Never mix newer Docker dependencies with our older daemon.
    group = ("utils/docker", "utils/dockerd", "utils/containerd", "utils/runc")
    newer_stack = any(versions[n] > version(RELEASES[n][0]) for n in group)
    if newer_stack:
        print("Leaving newer Docker stack to the feed and its dependency checks")
    elif "PKG_VERSION:=0.19.0" not in read("utils/tini").splitlines():
        raise ValueError("Review tini against the Dockerfile before upgrading Docker")

    for name, current in versions.items():
        target, digest = RELEASES[name]
        if current >= version(target) or (newer_stack and name in group):
            continue
        text = replace_one(read(name), pattern, target)
        text = replace_one(text, r"^PKG_HASH:=([0-9a-f]{64})$", digest)
        text = replace_one(text, r"^PKG_RELEASE:=([0-9]+)$", "1")
        if name in COMMITS:
            text = replace_one(text, r"^PKG_GIT_SHORT_COMMIT:=([0-9a-f]+)\b", COMMITS[name])
        changes[name] = text

    # Go embeds these extensionless schemas from the vendored jsonschema loader.
    cli = "utils/docker"
    recipe = changes.get(cli, read(cli))
    schemas = "vendor/github.com/santhosh-tekuri/jsonschema/v6/metaschemas"
    if "PKG_VERSION:=29.10.2" in recipe.splitlines():
        extra = r"^GO_PKG_INSTALL_EXTRA\s*:?=(.*)$"
        if schemas not in recipe.replace("\\\n", " ").split():
            match = re.search(extra, recipe, re.M)
            if not match:
                raise ValueError("Missing Docker GO_PKG_INSTALL_EXTRA")
            recipe = replace_one(recipe, extra, " " + schemas + " " + match[1].lstrip())
        changes[cli] = recipe

    # containerd 2.4.3 embeds non-Go files from NRI and urfave in its binaries.
    runtime = "utils/containerd"
    recipe = changes.get(runtime, read(runtime))
    if "PKG_VERSION:=2.4.3" in recipe.splitlines():
        assets = (
            "vendor/github.com/containerd/nri/pkg/version/info",
            "vendor/github.com/urfave/cli/v3/autocomplete",
            "vendor/github.com/urfave/cli-docs/v3/markdown.md.gotmpl",
        )
        extra = r"^GO_PKG_INSTALL_EXTRA[ \t]*:?=(.*)$"
        match = re.search(extra, recipe, re.M)
        if not match:
            raise ValueError("Missing containerd GO_PKG_INSTALL_EXTRA")
        existing = recipe.replace("\\\n", " ").split()
        missing = [path for path in assets if path not in existing]
        if missing:
            prefix = "\\\n\t" + " \\\n\t".join(missing) + " "
            changes[runtime] = replace_one(recipe, extra, prefix + match[1].lstrip())

    geo = "net/v2ray-geodata"
    text = read(geo)
    for key in ("geoip", "geosite"):
        target, digest = RELEASES[key]
        field = rf"^{key.upper()}_VER:=(\d+)$"
        old = re.search(field, text, re.M)
        if not old:
            raise ValueError(f"Missing {key} version")
        if int(old[1]) >= int(target):
            continue
        text = replace_one(text, field, target)
        block = rf"^define Download/{key}\n((?:(?!^endef)[\s\S])*)^endef"
        match = re.search(block, text, re.M)
        if not match:
            raise ValueError(f"Missing {key} download block")
        body = replace_one(match[1], r"^\s*HASH:=([0-9a-f]{64})$", digest)
        text = replace_one(text, block, body)
    changes[geo] = text

    for name, text in changes.items():
        if read(name) != text:
            print(f"Updating {name}")
            (feed / name / "Makefile").write_bytes(text.encode("utf-8"))


if __name__ == "__main__":
    update(Path(sys.argv[1]))
