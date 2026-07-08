# biomni-eval-single-anndata

Importable `eval_single_anndata` module for Biomni, backed by UCE (Universal
Cell Embeddings).

| | |
|---|---|
| **Upstream project** | UCE — https://github.com/snap-stanford/UCE |
| **Upstream distribution** | `uce-model` 0.1.4 on PyPI (the packaged UCE) |
| **Provides module** | `eval_single_anndata` (top-level), with `main` and `parse_args_uce` |
| **Upstream license** | MIT (see `LICENSE`) |
| **Used by** | `biomni.tool.genomics.get_uce_embeddings_scRNA` |

## Why it had to be ported

Biomni's tool does:

```python
from eval_single_anndata import main, parse_args_uce
parsed_args = parse_args_uce(custom_args)   # custom_args: list[str]
main(parsed_args, accelerator)
```

Upstream provides neither of those names in that shape:

* the repository ships `eval_single_anndata.py` as a **script** at the root —
  it does `from evaluate import AnndataProcessor`, a sibling module that only
  exists inside the checkout, so the file cannot be imported as a module;
* the PyPI packaging (`uce-model`) moves it to `uce.eval_single_anndata` and
  gives it a zero-argument `main()` that parses `sys.argv` itself — there is
  no `parse_args_uce` anywhere in the upstream history (checked across every
  revision of the file, 2023-10-16 → 2023-10-20, and `uce-model` 0.1.2–0.1.4).

Biomni's own source flags this tool as *"TODO: the environment is not ready for
this tool"*, so the import has never worked upstream.

## What the port changes

A thin adapter, upstream logic untouched:

* `parse_args_uce(argv)` — parses an explicit argument list with the upstream
  `parser` object (the same one the `uce-eval-single-anndata` console script
  uses), so `--adata_path`, `--dir`, `--species`, `--model_loc`,
  `--batch_size`, … behave exactly as upstream.
* `main(args, accelerator)` — the upstream `main()` body, taking the parsed
  arguments and an `accelerate.Accelerator` instead of reading `sys.argv`:
  `AnndataProcessor(args, accelerator)` → `preprocess_anndata()` →
  `generate_idxs()` → `run_evaluation()`.

Dependency pins are relaxed: upstream's `requirements.txt` pins
`numpy==1.26.4`, `torch==2.1.1`, `scanpy==1.10.2`, `accelerate==0.24.0`,
`requests==2.25.1`, `urllib3==1.26.6` — all incompatible with the Biomni
environment (NumPy 2.1, torch 2.16, requests 2.34). The PyPI `uce-model`
distribution already declares loose pins, so no code patch is needed for
that.

## Install

This subproject is an independent uv project: it has its own `pyproject.toml`,
its own `uv.lock` (checked in alongside the source) and its own `.venv`.

Standalone:

```bash
cd subprojects/eval-single-anndata
uv sync --frozen      # reproduce the checked-in uv.lock exactly
uv run python -c "from eval_single_anndata import main, parse_args_uce; print('ok')"
```

Into the Biomni environment — the root project declares this subproject as an
editable path source in its `full` extra:

```bash
uv sync --extra full
```

## Verify

```bash
uv run python -c "
from eval_single_anndata import main, parse_args_uce
args = parse_args_uce(['--adata_path', 'x.h5ad', '--dir', '/tmp/uce', '--species', 'human'])
print('parsed:', vars(args))
"
```

## Runtime notes

* The model weights (`all_tokens.torch`, protein embeddings, species offsets)
  are downloaded on first use and cached in the working directory.
* UCE expects a CUDA GPU with 8 GB+ VRAM for the 33-layer model; the 4-layer
  model is lighter. On CPU it works but is slow.

## What is *not* verified

The adapter's **argument parsing and importability are verified**
(`parse_args_uce` returns the expected namespace, `main` is importable), but
`main()` has **not been executed end-to-end**: that requires the UCE model
weights (downloaded on first use), an `.h5ad` input and a CUDA GPU. The
upstream `uce/eval_single_anndata.py` logic itself is unchanged — the adapter
only removes the `sys.argv` reading.
