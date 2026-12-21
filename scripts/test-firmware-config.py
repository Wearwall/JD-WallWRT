#!/usr/bin/env python3
"""Exercise the production Athena audit CLI without building firmware."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
CHECKER = ROOT / "scripts" / "firmware-config.py"
CONFIGS = ROOT / "configs"
PACKAGED = "CONFIG_PACKAGE_vmlinux-btf"
BUILTIN = "CONFIG_PACKAGE_vmlinux-btf-builtin"


def run_audit(path, packages, flavor):
    return subprocess.run(
        [sys.executable, str(CHECKER), "audit", str(path), str(packages), flavor],
        capture_output=True, text=True, check=False,
    )


with TemporaryDirectory() as tmp:
    config = Path(tmp) / ".config"
    for flavor in ("immortalwrt", "libwrt"):
        packages = CONFIGS / f"{flavor}-packages.txt"
        base = "\n".join(p.read_text() for p in (
            CONFIGS / "roc-base.config", CONFIGS / "device.config",
            CONFIGS / f"{flavor}.config", packages,
        ))
        config.write_text(base)
        good = run_audit(config, packages, flavor)
        assert good.returncode == 0, good.stdout + good.stderr

        # Fixture for the old #64 policy: require the opposite provider.
        config.write_text(base + f"\n# {PACKAGED} is not set\n{BUILTIN}=y\n")
        bad = run_audit(config, packages, flavor)
        assert bad.returncode == 1, bad.stdout + bad.stderr
        assert f"{PACKAGED}=n (expected y)" in bad.stderr, bad.stderr
        assert f"{BUILTIN}=y (expected n)" in bad.stderr, bad.stderr

        # A loadable package is not sufficient when the image needs it installed.
        config.write_text(base + f"\n{PACKAGED}=m\n")
        modular = run_audit(config, packages, flavor)
        assert modular.returncode == 1, modular.stdout + modular.stderr
        assert f"{PACKAGED}=m (expected y)" in modular.stderr, modular.stderr
        print(f"{flavor}: packaged provider accepted; inverted and modular rejected")
