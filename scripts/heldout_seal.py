#!/usr/bin/env python3
"""Seal, verify and (gated) unseal the held-out set.

Add `--set heldout2` anywhere in the arguments to work on the second set instead
(fable/sealed2/heldout2.tar.enc, keychain service speclock-heldout2); heldout3, heldout4, heldout5, heldout6, heldout7 and heldout8
(sealed3/ to sealed8/, services speclock-heldout3/4/5/6/7/8) work the same way. The T6 gate still applies;
heldout8 also needs evidence/PROTOCOL-AMENDMENT-2.md committed (unchanged since its commit).
heldout9 (sealed9/, service speclock-heldout9) needs evidence/PROTOCOL-AMENDMENT-3.md committed the same way.
final12 (sealed12/, service speclock-final12) is the W28A synthetic FINAL set (no gate).

seal <plaintext-dir>   tar + openssl aes-256-cbc -pbkdf2 -> fable/sealed/heldout.tar.enc,
                       passphrase generated here and stored in the macOS keychain
                       (service speclock-heldout, account chair), sha256 -> heldout.sha256.
verify                 recompute the archive sha256 and compare with heldout.sha256.
unseal <dest-dir>      decrypt into dest-dir; refuses unless evidence/T6-pass.json exists
                       (the seeded run must have passed first).
The passphrase is never printed. The sealed archive lives outside the repo.
"""
import hashlib
import os
import secrets
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GATE = ROOT / "evidence" / "T6-pass.json"
AMEND2 = "evidence/PROTOCOL-AMENDMENT-2.md"  # set 8 opens only after this file is committed (W20C)
AMEND3 = "evidence/PROTOCOL-AMENDMENT-3.md"  # set 9 opens only after this file is committed (W23C)
ACCOUNT = "chair"
SETS = {"heldout": ("sealed", "heldout", "speclock-heldout"), "heldout2": ("sealed2", "heldout2", "speclock-heldout2"),
        "heldout3": ("sealed3", "heldout3", "speclock-heldout3"),
        "heldout4": ("sealed4", "heldout4", "speclock-heldout4"),
        "heldout5": ("sealed5", "heldout5", "speclock-heldout5"),
        "heldout6": ("sealed6", "heldout6", "speclock-heldout6"),
        "heldout7": ("sealed7", "heldout7", "speclock-heldout7"),
        "heldout8": ("sealed8", "heldout8", "speclock-heldout8"),
        "heldout9": ("sealed9", "heldout9", "speclock-heldout9"),
        "final12": ("sealed12", "final12", "speclock-final12")}  # W28A synthetic FINAL, no amendment gate


def select(name: str) -> None:
    global SEALED, ARCHIVE, SHA, SERVICE, ARCNAME
    sub, ARCNAME, SERVICE = SETS[name]
    SEALED = Path(os.environ.get("SPECLOCK_SEALED_DIR", ROOT.parent.parent / "fable" / sub))
    ARCHIVE, SHA = SEALED / f"{ARCNAME}.tar.enc", SEALED / f"{ARCNAME}.sha256"


select("heldout")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def keychain_get() -> str:
    r = subprocess.run(["security", "find-generic-password", "-s", SERVICE, "-a", ACCOUNT, "-w"],
                       capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"no passphrase in keychain ({SERVICE}/chair)")
    return r.stdout.strip()


def openssl(mode: str, src: Path, dst: Path, pw: str) -> None:
    env = dict(os.environ, HELDOUT_PW=pw)
    r = subprocess.run(["openssl", "enc", mode, "-aes-256-cbc", "-pbkdf2", "-salt", "-pass", "env:HELDOUT_PW",
                        "-in", str(src), "-out", str(dst)], env=env, capture_output=True, text=True)
    if r.returncode:
        sys.exit("openssl failed (wrong passphrase or corrupt archive)")


def seal(plain: Path) -> None:
    if ARCHIVE.exists():
        sys.exit("already sealed; refusing to overwrite " + str(ARCHIVE))
    SEALED.mkdir(parents=True, exist_ok=True)
    pw = secrets.token_urlsafe(32)
    with tempfile.TemporaryDirectory() as td:
        tar = Path(td) / "h.tar"
        with tarfile.open(tar, "w") as t:
            t.add(plain, arcname=ARCNAME)
        openssl("-e", tar, ARCHIVE, pw)
    subprocess.run(["security", "add-generic-password", "-s", SERVICE, "-a", ACCOUNT, "-w", pw, "-U"], check=True)
    SHA.write_text(sha256(ARCHIVE) + "\n")
    print("sealed; sha256", SHA.read_text().strip())


def verify() -> None:
    ok = sha256(ARCHIVE) == SHA.read_text().strip()
    print("OK" if ok else "MISMATCH")
    sys.exit(0 if ok else 1)


def committed_unchanged(rel: str) -> bool:
    """True when ROOT/rel exists, is tracked by git and has no uncommitted change."""
    if not (ROOT / rel).exists():
        return False
    git = ["git", "-C", str(ROOT)]
    tracked = subprocess.run(git + ["ls-files", "--error-unmatch", rel], capture_output=True).returncode == 0
    clean = subprocess.run(git + ["diff", "--quiet", "HEAD", "--", rel], capture_output=True).returncode == 0
    return tracked and clean


def amendment2_committed() -> bool:
    """True when evidence/PROTOCOL-AMENDMENT-2.md exists, is tracked by git and has no uncommitted change."""
    return committed_unchanged(AMEND2)


def amendment3_committed() -> bool:
    """True when evidence/PROTOCOL-AMENDMENT-3.md exists, is tracked by git and has no uncommitted change (set 9 gate)."""
    return committed_unchanged(AMEND3)


def unseal(dest: Path) -> None:
    if not GATE.exists():
        sys.exit("refused: evidence/T6-pass.json missing (seeded run T6 must pass first)")
    if ARCNAME == "heldout8" and not amendment2_committed():
        sys.exit("refused: heldout8 needs evidence/PROTOCOL-AMENDMENT-2.md committed (and unchanged) first")
    if ARCNAME == "heldout9" and not amendment3_committed():
        sys.exit("refused: heldout9 needs evidence/PROTOCOL-AMENDMENT-3.md committed (and unchanged) first")
    verify_ok = sha256(ARCHIVE) == SHA.read_text().strip()
    if not verify_ok:
        sys.exit("refused: archive hash mismatch")
    dest.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        tar = Path(td) / "h.tar"
        openssl("-d", ARCHIVE, tar, keychain_get())
        with tarfile.open(tar) as t:
            t.extractall(dest, filter="data")
    print("unsealed into", dest)


def main(argv: list[str]) -> None:
    if "--set" in argv:
        i = argv.index("--set")
        if i + 1 >= len(argv) or argv[i + 1] not in SETS:
            sys.exit("--set takes one of: " + ", ".join(SETS))
        select(argv[i + 1])
        argv = argv[:i] + argv[i + 2:]
    if len(argv) >= 2 and argv[0] == "seal":
        seal(Path(argv[1]))
    elif argv[:1] == ["verify"]:
        verify()
    elif len(argv) >= 2 and argv[0] == "unseal":
        unseal(Path(argv[1]))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
