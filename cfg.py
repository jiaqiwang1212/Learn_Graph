#!/usr/bin/env python3
"""Generate Control Flow Graph (CFG) images from C/C++ source or LLVM IR.

Workflow:
  .cpp/.c  ->  clang++ -S -emit-llvm -O0  ->  .ll
  .ll      ->  opt -passes=dot-cfg         ->  .funcname.dot
  .dot     ->  dot -Tpng                   ->  cfg_funcname.png

Usage:
  python cfg.py <file.cpp|file.c|file.ll> [output_dir]
  python cfg.py --only <file>   # simplified CFG, no IR in nodes

Binaries (override via env vars CLANG_BIN, OPT_BIN, DOT_BIN):
  LLVM bin: /data/wangjiaqi/.triton/llvm/llvm-87717bf9-ubuntu-x64/bin/
  dot:      /data/wangjiaqi/Software/miniconda3/bin/dot
"""

import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

LLVM_BIN = "/data/wangjiaqi/.triton/llvm/llvm-87717bf9-ubuntu-x64/bin"
CLANG   = os.environ.get("CLANG_BIN",  f"{LLVM_BIN}/clang++")
OPT     = os.environ.get("OPT_BIN",    f"{LLVM_BIN}/opt")
DOT     = os.environ.get("DOT_BIN",    "/data/wangjiaqi/Software/miniconda3/bin/dot")


def run(cmd: list[str], cwd: Path | None = None) -> None:
    result = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"Error running {Path(cmd[0]).name}:\n{result.stderr}", file=sys.stderr)
        sys.exit(1)


def compile_to_ir(src: Path, tmp_ll: Path) -> None:
    """Compile C/C++ source to LLVM IR using clang."""
    print(f"Compiling {src.name} -> IR ...")
    run([
        CLANG,
        "-S", "-emit-llvm",
        "-O0",
        "-fno-discard-value-names",
        "-o", str(tmp_ll),
        str(src.resolve()),
    ])


def preprocess_ir(text: str) -> str:
    """Fix IR so opt can parse it:
    1. Quote C++ demangled names like @foo(int) -> @"foo(int)"
    2. Strip debug metadata refs that may be undefined in incomplete IR
    """
    lines = []
    for line in text.splitlines():
        if re.match(r'\s*#dbg_\w+\s*\(', line):
            continue
        if re.search(r'call void @llvm\.dbg\.\w+', line):
            continue
        line = re.sub(r',\s*!\w[\w.]* !\d+', '', line)
        line = re.sub(r'\s*!dbg !\d+\s*(?=\{)', '', line)
        lines.append(line)

    text = '\n'.join(lines)
    text = re.sub(
        r'@(\w[\w.$]*)(\([^()]*\))(?=\s*\()',
        lambda m: f'@"{m.group(1)}{m.group(2)}"',
        text,
    )
    return text


def generate_cfg(ll_file: Path, out_dir: Path, cfg_only: bool = False) -> None:
    out_dir = out_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    original = ll_file.read_text()
    fixed = preprocess_ir(original)

    tmp = Path(tempfile.mktemp(suffix=".ll"))
    tmp.write_text(fixed)

    passes = "dot-cfg-only" if cfg_only else "dot-cfg"
    print(f"Running opt ({passes}) ...")
    try:
        run([OPT, f"-passes={passes}", "-disable-output", str(tmp.resolve())], cwd=out_dir)
    finally:
        tmp.unlink(missing_ok=True)

    dot_files = list(out_dir.glob(".*.dot"))
    if not dot_files:
        print("No .dot files generated — check the file has function definitions.")
        sys.exit(1)

    print(f"Converting {len(dot_files)} .dot file(s) to PNG ...")
    for dot_file in sorted(dot_files):
        func_name = dot_file.stem.lstrip(".")
        png_file = out_dir / f"cfg_{func_name}.png"
        run([DOT, "-Tpng", str(dot_file), "-o", str(png_file)])
        print(f"  -> {png_file}")
        dot_file.unlink()


def main() -> None:
    args = sys.argv[1:]
    cfg_only = "--only" in args
    args = [a for a in args if a != "--only"]

    if not args:
        print(f"Usage: {sys.argv[0]} [--only] <file.cpp|file.c|file.ll> [output_dir]")
        print("  --only   use dot-cfg-only (no IR instructions in nodes)")
        sys.exit(1)

    src = Path(args[0])
    out_dir = Path(args[1]) if len(args) > 1 else Path("cfg_output")

    if not src.exists():
        print(f"Error: {src} not found")
        sys.exit(1)

    if src.suffix in (".c", ".cpp", ".cc", ".cxx"):
        tmp_ll = Path(tempfile.mktemp(suffix=".ll"))
        try:
            compile_to_ir(src, tmp_ll)
            generate_cfg(tmp_ll, out_dir, cfg_only)
        finally:
            tmp_ll.unlink(missing_ok=True)
    elif src.suffix == ".ll":
        generate_cfg(src, out_dir, cfg_only)
    else:
        print(f"Error: unsupported file type '{src.suffix}' (expected .cpp/.c/.ll)")
        sys.exit(1)


if __name__ == "__main__":
    main()
