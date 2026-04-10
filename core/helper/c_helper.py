import sys  
import os  
import re  
import glob  
import subprocess  

     
def build_cpp_args(  
    fake_libc_path: str | None,  
    extra_include_dirs: list[str] | None,  
) -> list[str]:  
    args = []  
    if fake_libc_path:  
        args.append(f'-I{fake_libc_path}')  
    for d in (extra_include_dirs or []):  
        args.append(f'-I{d}')  
    return args  
  
  
def get_c_files(root: str) -> list[str]:  
    files = glob.glob(os.path.join(root, '**', '*.c'), recursive=True)  
    if not files:  
        print(f"No .c files found under {root}", file=sys.stderr)  
        sys.exit(1)  
    return files  

def find_macros_in_file(filepath: str, identifier: str) -> list[dict]:  
    """Search a single file for #define lines matching the identifier."""  
    pattern = r'^\s*#\s*define\s+' + re.escape(identifier) + r'\b'  
    results = []  
    try:  
        proc = subprocess.run(  
            ['grep', '-nE', pattern, filepath],  
            capture_output=True, text=True  
        )  
        for line in proc.stdout.strip().splitlines():  
            lineno, _, text = line.partition(':')  
            results.append({'file': filepath, 'line': int(lineno), 'text': text.strip()})  
    except FileNotFoundError:  
        with open(filepath, encoding='utf-8', errors='replace') as f:  
            for i, line in enumerate(f, 1):  
                if re.search(pattern, line):  
                    results.append({'file': filepath, 'line': i, 'text': line.strip()})  
    return results  
  
  
def find_macros_in_tree(root: str, identifier: str) -> list[dict]:  
    """Grep for #define macros across all .c and .h files under root."""  
    results = []  
    for ext in ('*.c', '*.h'):  
        for fpath in glob.glob(os.path.join(root, '**', ext), recursive=True):  
            results.extend(find_macros_in_file(fpath, identifier))  
    return results  

def find_usages_grep(root: str, identifier: str) -> list[dict]:  
    """Grep for all word-boundary occurrences across .c and .h files."""  
    pattern = r'\b' + re.escape(identifier) + r'\b'  
    results = []  
    try:  
        proc = subprocess.run(  
            ['grep', '-rnE', '--include=*.c', '--include=*.h', pattern, root],  
            capture_output=True, text=True, timeout=60  
        )  
        for line in proc.stdout.strip().splitlines():  
            parts = line.split(':', 2)  
            if len(parts) >= 3:  
                try:  
                    results.append({  
                        'file': parts[0],  
                        'line': int(parts[1]),  
                        'text': parts[2].strip(),  
                    })  
                except ValueError:  
                    pass  
    except (FileNotFoundError, subprocess.TimeoutExpired):  
        pass  
    return results  
  
  
def find_usages_grep_single(filepath: str, identifier: str) -> list[dict]:  
    """Grep for all word-boundary occurrences in a single file."""  
    pattern = r'\b' + re.escape(identifier) + r'\b'  
    results = []  
    try:  
        proc = subprocess.run(  
            ['grep', '-nE', pattern, filepath],  
            capture_output=True, text=True  
        )  
        for line in proc.stdout.strip().splitlines():  
            lineno, _, text = line.partition(':')  
            results.append({'file': filepath, 'line': int(lineno), 'text': text.strip()})  
    except FileNotFoundError:  
        with open(filepath, encoding='utf-8', errors='replace') as f:  
            for i, line in enumerate(f, 1):  
                if re.search(pattern, line):  
                    results.append({'file': filepath, 'line': i, 'text': line.strip()})  
    return results  