"""Build both distribution ROMs exclusively from verified SeaBIOS sources."""
import hashlib
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile

ARCHIVE = "seabios-rel-1.16.2.tar.gz"
SOURCE = "bdb27047346c07451ee03fa172fd7fd8f5918af6e57620d54255d8203ab6b90b"
CONFIG = "28672dabbaa31367b75622efc0f7faae0965818d2aa70ed4bcd58dd1547feb17"
ROMS = {
    "seabios.bin": "bb35ab61b9566b0d65328b0c7c3eea6adea52824a642f41b2792acc84982be15",
    "vgabios.bin": "84f1f09a4e7ce66bb203f7f569af6f1068bfb1c6fe1ff4ea35713a3cd241f4df",
}


def checked(path, expected, label):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"Unexpected {label} hash for {path}")
    return data


def build(folder):
    with tempfile.TemporaryDirectory() as tmp:
        # Copy the checked bytes before extraction. Use the release version
        # mechanism so no .git metadata, hostname or timestamp is required.
        src = Path(tmp) / ARCHIVE
        src.write_bytes(checked(folder / ARCHIVE, SOURCE, "source"))
        config = checked(folder / "seabios.config", CONFIG, "configuration")
        with tarfile.open(src, "r:gz") as archive:
            archive.extractall(tmp, filter="data")
        tree = Path(tmp) / "seabios-rel-1.16.2"
        (tree / ".config").write_bytes(config)
        (tree / ".version").write_text("rel-1.16.2-0-gea1b7a0\n")
        subprocess.run(["make", "-j2", "EXTRAVERSION=-snowch-labs"], cwd=tree,
                       env={"PATH": os.environ["PATH"], "LC_ALL": "C", "TZ": "UTC"}, check=True)
        return {name: checked(tree / "out" / name.removeprefix("sea"), digest, "ROM")
                for name, digest in ROMS.items()}


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    for name, data in build(root / "licences/emulator/seabios").items():
        if (root / "runtime/v64" / name).read_bytes() != data:
            raise SystemExit(f"Archive firmware mismatch: {name}")
        print(f"{name} matches the source build")
