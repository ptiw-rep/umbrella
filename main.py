#!/usr/bin/env python3  
"""  
find_identifier.py - Find C identifier definitions and blast radius.  
  
Handles: macros (#define), structs, enums, unions, typedefs, functions.  
Definitions in headers are found automatically via preprocessor inlining.  
Blast radius shows all places in the codebase that reference the identifier.  
  
Commands:  
  parse    <root> [fake_libc]            Cache all .c files (skip already-cached)  
  reparse  <root> [fake_libc]            Clear cache, then re-parse all files  
  find     <root> <id> [fake_libc]       Find definition (uses cache, parses on-demand)  
  blast    <root> <id> [fake_libc]       Definition + blast radius (uses cache)  
  clear-cache                            Wipe the cache directory  
  
Single-file variants (no caching):  
  find  --file <file.c> <id> [fake_libc]  
  blast --file <file.c> <id> [fake_libc]  
"""  
  
import sys
import os
import glob  
import hashlib  
import pickle  
import shutil  
     
from pycparser import parse_file as _pycparser_parse_file
  
from umbrella.core.radius.BlastRadiusVisitor import BlastRadiusVisitor
from umbrella.core.index.IndexBuilder import IndexBuilder

from umbrella.core.helper.c_helper import build_cpp_args, get_c_files, find_usages_grep, find_usages_grep_single, find_macros_in_tree, find_macros_in_file
from umbrella.core.display.output import display_results

# ---------------------------------------------------------------------------  
# Const Params  
# ---------------------------------------------------------------------------  
_CACHE_DIR = '.ast_cache'  
  
_USAGE = __doc__  
  
# ---------------------------------------------------------------------------  
# AST cache  
# ---------------------------------------------------------------------------  
def _headers_mtime(root: str) -> float:  
    """Return the most recent mtime of any .h file under root."""  
    mtimes = [  
        os.path.getmtime(p)  
        for p in glob.glob(os.path.join(root, '**', '*.h'), recursive=True)  
    ]  
    return max(mtimes, default=0.0)  
  
  
def _cache_key(filepath: str, cpp_args: list[str], headers_mtime: float) -> str:  
    """Cache key = hash of (absolute path + mtime + headers_mtime + cpp_args)."""  
    mtime = os.path.getmtime(filepath)  
    raw = f"{os.path.abspath(filepath)}:{mtime}:{headers_mtime}:{':'.join(cpp_args)}"  
    return hashlib.md5(raw.encode()).hexdigest()  
  
  
def parse_file_cached(  
    filepath: str,  
    cpp_args: list[str],  
    headers_mtime: float = 0.0,  
    cache_dir: str = _CACHE_DIR,  
):  
    """  
    Parse a C file, returning a cached AST if the file is unchanged.  
    Cache is invalidated when the .c file's mtime or any header's mtime changes.  
    """  
    os.makedirs(cache_dir, exist_ok=True)  
    cache_path = os.path.join(  
        cache_dir, _cache_key(filepath, cpp_args, headers_mtime) + '.pkl'  
    )  
  
    if os.path.exists(cache_path):  
        try:  
            with open(cache_path, 'rb') as f:  
                return pickle.load(f)  
        except Exception:  
            pass  # corrupted — fall through and re-parse  
  
    ast = _pycparser_parse_file(filepath, use_cpp=True, cpp_args=cpp_args)  
  
    try:  
        with open(cache_path, 'wb') as f:  
            pickle.dump(ast, f, protocol=pickle.HIGHEST_PROTOCOL)  
    except Exception:  
        pass  # non-fatal  
  
    return ast  
  
# ---------------------------------------------------------------------------  
# Definition index builder  
# ---------------------------------------------------------------------------   
def build_index(  
    c_files: list[str],  
    fake_libc_path: str | None = None,  
    extra_include_dirs: list[str] | None = None,  
    headers_mtime: float = 0.0,  
) -> dict[str, list[dict]]:  
    """  
    Parse all given .c files and build a unified definition index.  
    Uses the AST cache; parses on-demand for any file not yet cached.  
    """  
    builder = IndexBuilder()  
    cpp_args = build_cpp_args(fake_libc_path, extra_include_dirs)  
  
    for fpath in c_files:  
        try:  
            ast = parse_file_cached(fpath, cpp_args, headers_mtime=headers_mtime)  
            builder.visit(ast)  
        except Exception as e:  
            print(f"  [skip] {fpath}: {e}", file=sys.stderr)  
  
    return builder.index  

  
def compute_blast_radius(  
    identifier: str,  
    c_files: list[str],  
    fake_libc_path: str | None = None,  
    extra_include_dirs: list[str] | None = None,  
    headers_mtime: float = 0.0,  
) -> list[dict]:  
    """  
    Find all AST-level references to identifier across all .c files.  
    Uses the AST cache; parses on-demand for any file not yet cached.  
    """  
    cpp_args = build_cpp_args(fake_libc_path, extra_include_dirs)  
    visitor = BlastRadiusVisitor(identifier)  
  
    for fpath in c_files:  
        try:  
            ast = parse_file_cached(fpath, cpp_args, headers_mtime=headers_mtime)  
            visitor.visit(ast)  
        except Exception as e:  
            print(f"  [skip] {fpath}: {e}", file=sys.stderr)  
  
    return sorted(visitor.references, key=lambda r: (r['file'], r['line']))
  
  
# ---------------------------------------------------------------------------  
# Command implementations  
# ---------------------------------------------------------------------------  
  
def _cmd_parse(root: str, fake_libc: str | None, force: bool = False):  
    if force:  
        shutil.rmtree(_CACHE_DIR, ignore_errors=True)  
        print("Cache cleared. Re-parsing all files...", file=sys.stderr)  
    else:  
        print("Parsing (skipping already-cached files)...", file=sys.stderr)  
  
    c_files = get_c_files(root)  
    cpp_args = build_cpp_args(fake_libc, None)  
    h_mtime = _headers_mtime(root)  
  
    ok = skipped = 0  
    for fpath in c_files:  
        try:  
            parse_file_cached(fpath, cpp_args, headers_mtime=h_mtime)  
            print(f"  [ok]   {fpath}", file=sys.stderr)  
            ok += 1  
        except Exception as e:  
            print(f"  [skip] {fpath}: {e}", file=sys.stderr)  
            skipped += 1  
  
    print(f"\nDone. {ok} cached, {skipped} skipped.", file=sys.stderr)  
  
  
def _cmd_find(root: str, identifier: str, fake_libc: str | None):  
    c_files = get_c_files(root)  
    h_mtime = _headers_mtime(root)  
  
    print("Building definition index (using cache where available)...", file=sys.stderr)  
    index = build_index(c_files, fake_libc_path=fake_libc, headers_mtime=h_mtime)  
    macro_hits = find_macros_in_tree(root, identifier)  
  
    display_results(identifier, index, macro_hits)  
  
  
def _cmd_blast(root: str, identifier: str, fake_libc: str | None):  
    c_files = get_c_files(root)  
    h_mtime = _headers_mtime(root)  
  
    print("Building definition index (using cache where available)...", file=sys.stderr)  
    index = build_index(c_files, fake_libc_path=fake_libc, headers_mtime=h_mtime)  
  
    print(f"Computing blast radius for '{identifier}'...", file=sys.stderr)  
    blast_radius = compute_blast_radius(  
        identifier, c_files, fake_libc_path=fake_libc, headers_mtime=h_mtime  
    )  
  
    macro_hits = find_macros_in_tree(root, identifier)  
    grep_usages = find_usages_grep(root, identifier)  
  
    display_results(identifier, index, macro_hits, blast_radius, grep_usages)  
  
  
# ---------------------------------------------------------------------------  
# CLI  
# ---------------------------------------------------------------------------  
  
def main():  
    args = sys.argv[1:]  
  
    if not args or args[0] in ('-h', '--help'):  
        print(_USAGE)  
        sys.exit(0)  
  
    command = args[0]  
    rest = args[1:]  
  
    # ---- Cache management commands ----  
    if command == 'clear-cache':  
        shutil.rmtree(_CACHE_DIR, ignore_errors=True)  
        print("Cache cleared.", file=sys.stderr)  
        return  
  
    if command == 'parse':  
        if not rest:  
            print(_USAGE); sys.exit(1)  
        _cmd_parse(rest[0], rest[1] if len(rest) > 1 else None, force=False)  
        return  
  
    if command == 'reparse':  
        if not rest:  
            print(_USAGE); sys.exit(1)  
        _cmd_parse(rest[0], rest[1] if len(rest) > 1 else None, force=True)  
        return  
  
    # ---- Query commands ----  
    if command not in ('find', 'blast'):  
        print(f"Unknown command: {command!r}\n")  
        print(_USAGE); sys.exit(1)  
  
    single_file_mode = '--file' in rest  
    if single_file_mode:  
        rest = [a for a in rest if a != '--file']  
  
    if len(rest) < 2:  
        print(_USAGE); sys.exit(1)  
  
    path       = rest[0]  
    identifier = rest[1]  
    fake_libc  = rest[2] if len(rest) > 2 else None  
  
    if single_file_mode:  
        cpp_args = build_cpp_args(fake_libc, None)  
        print(f"Parsing {path} ...", file=sys.stderr)  
        try:  
            ast = _pycparser_parse_file(path, use_cpp=True, cpp_args=cpp_args)  
        except Exception as e:  
            print(f"Parse error: {e}", file=sys.stderr)  
            sys.exit(1)  
  
        builder = IndexBuilder()  
        builder.visit(ast)  
        macro_hits = find_macros_in_file(path, identifier)  
  
        blast_radius = grep_usages = None  
        if command == 'blast':  
            visitor = BlastRadiusVisitor(identifier)  
            visitor.visit(ast)  
            blast_radius = sorted(visitor.references, key=lambda r: (r['file'], r['line']))  
            grep_usages  = find_usages_grep_single(path, identifier)  
  
        display_results(identifier, builder.index, macro_hits, blast_radius, grep_usages)  
  
    else:  
        if command == 'find':  
            _cmd_find(path, identifier, fake_libc)  
        else:  
            _cmd_blast(path, identifier, fake_libc)  
  
  
if __name__ == '__main__':  
    main()