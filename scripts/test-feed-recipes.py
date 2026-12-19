#!/usr/bin/env python3
"""Exercise feed changes on copies of the upstream Makefiles, without make."""
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory

recipes = runpy.run_path(str(Path(__file__).with_name("update-feed-recipes.py")))
update = recipes["update"]
targets = recipes["RELEASES"]
names = [name for name in targets if "/" in name]
names += ["net/v2ray-geodata", "lang/rust", "utils/tini"]

with TemporaryDirectory() as temp:
    root = Path(temp)
    files = {name: root / name / "Makefile" for name in names}
    for name, dest in files.items():
        dest.parent.mkdir(parents=True)
        dest.write_bytes((Path(sys.argv[1]) / name / "Makefile").read_bytes())
    rust = files["lang/rust"]
    rust.write_bytes(rust.read_bytes().replace(b"download-ci-llvm=false", b"download-ci-llvm=true"))
    update(root)
    assert b"download-ci-llvm=false" in rust.read_bytes()
    snapshot = {path: path.read_bytes() for path in files.values()}
    update(root)
    assert all(path.read_bytes() == data for path, data in snapshot.items())
    for name, (target, digest) in targets.items():
        if name in files:
            body = files[name].read_text()
            if f"PKG_VERSION:={target}\n" in body:
                assert f"PKG_HASH:={digest}" in body
        else:
            body = files["net/v2ray-geodata"].read_text()
            if f"{name.upper()}_VER:={target}\n" in body:
                assert digest in body
    cli = files["utils/docker"]
    cli.write_bytes(cli.read_bytes().replace(b"PKG_VERSION:=29.10.2", b"PKG_VERSION:=99.0.0"))
    before = cli.read_bytes()
    update(root)
    assert cli.read_bytes() == before
    rust.write_bytes(b"# Unknown upstream layout")
    try:
        update(root)
    except ValueError as exc:
        assert "llvm" in str(exc)
    else:
        raise AssertionError("Unrecognized Rust recipe accepted")
print("Feed checks passed")
