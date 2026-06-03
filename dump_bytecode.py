import dis
import sys
import types
import marshal
import struct


def dump_code_object(code: types.CodeType, indent: int = 0) -> None:
    prefix = "  " * indent
    print(f"{prefix}=== Code: {code.co_name} (file: {code.co_filename}, line {code.co_firstlineno}) ===")
    print(f"{prefix}  args={code.co_varnames[:code.co_argcount]}, "
          f"locals={code.co_varnames}, "
          f"freevars={code.co_freevars}, "
          f"cellvars={code.co_cellvars}")
    print(f"{prefix}  consts={code.co_consts}")
    print(f"{prefix}  names={code.co_names}")
    print()
    dis.disassemble(code)
    print()

    # Recurse into nested code objects (functions, comprehensions, classes)
    for const in code.co_consts:
        if isinstance(const, types.CodeType):
            dump_code_object(const, indent + 1)


def dump_from_source(path: str) -> None:
    with open(path, "r", encoding="utf-8") as f:
        source = f.read()
    code = compile(source, path, "exec")
    print(f"Bytecode dump of: {path}\n")
    dump_code_object(code)


def dump_from_pyc(path: str) -> None:
    with open(path, "rb") as f:
        magic = f.read(4)
        # PEP 552: 4-byte flags field after magic (Python 3.8+)
        flags = struct.unpack("<I", f.read(4))[0]
        if flags == 0:
            f.read(8)  # timestamp + source size
        else:
            f.read(8)  # hash
        code = marshal.load(f)
    print(f"Bytecode dump of .pyc: {path}  (magic={magic.hex()})\n")
    dump_code_object(code)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python dump_bytecode.py <file.py|file.pyc>")
        sys.exit(1)

    target = sys.argv[1]
    if target.endswith(".pyc"):
        dump_from_pyc(target)
    else:
        dump_from_source(target)
