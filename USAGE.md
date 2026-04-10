# Usage Guide

## Step 1 — Parse Your Codebase
*(Run once, or after source changes)*

### Parse all `.c` files and cache their ASTs
```bash
python find_identifier.py parse ./src
````

### Parse with standard library headers (`stdio.h`, `stdint.h`, etc.)

```bash
python find_identifier.py parse ./src ./pycparser/utils/fake_libc_include
```

### Force re-parse everything (after editing source files)

```bash
python find_identifier.py reparse ./src ./pycparser/utils/fake_libc_include
```

---

## Step 2 — Query Identifiers

*(Fast — uses cache)*

### Find the definition of an identifier

```bash
python find_identifier.py find ./src MyStruct
python find_identifier.py find ./src my_function ./pycparser/utils/fake_libc_include
python find_identifier.py find ./src MY_MACRO
```

### Find definition + blast radius (all references)

```bash
python find_identifier.py blast ./src MyStruct
python find_identifier.py blast ./src my_function ./pycparser/utils/fake_libc_include
```

---

## Single-File Mode

*(No caching — useful for quick checks)*

```bash
python find_identifier.py find  --file ./src/main.c MyEnum
python find_identifier.py blast --file ./src/main.c my_function
```

---

## Cache Management

```bash
python find_identifier.py clear-cache
```

---

## Output Sections Explained

| Section      | How Found                      | What It Shows                                  |
| ------------ | ------------------------------ | ---------------------------------------------- |
| MACRO        | grep on raw `.c/.h`            | `#define IDENTIFIER ...` lines                 |
| FUNCTION     | pycparser AST                  | Full function definition + file and line       |
| STRUCT       | pycparser AST                  | Full struct definition + file and line         |
| ENUM         | pycparser AST                  | Full enum definition + file and line           |
| TYPEDEF      | pycparser AST                  | Typedef definition + file and line             |
| DECLARATION  | pycparser AST                  | Variable/function declarations                 |
| BLAST RADIUS | pycparser AST (full traversal) | All AST nodes referencing the identifier       |
| GREP USAGES  | grep on raw files              | Every line containing the identifier as a word |

---

## Important Notes

* **Re-parse responsibility**
  The cache is **NOT automatically invalidated** when header files change.
  Run `reparse` after editing source files.

* **`fake_libc_include`**
  Required when your code uses standard headers.
  Not included in the pip package — clone the `pycparser` repo to obtain it.

* **Parse failures**
  Files using GCC-specific extensions (`__attribute__`, `__builtin_*`) will be skipped with a `[skip]` warning.
  Other files will still be processed.

* **Macros handling**
  Macros are always found via `grep`, since the C preprocessor expands them before `pycparser` sees the code.