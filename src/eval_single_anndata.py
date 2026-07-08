"""Importable ``eval_single_anndata`` for Biomni.

``biomni.tool.genomics.get_uce_embeddings_scRNA`` does::

    from eval_single_anndata import main, parse_args_uce
    parsed_args = parse_args_uce(custom_args)   # custom_args is a list[str]
    main(parsed_args, accelerator)

Upstream UCE (``snap-stanford/UCE``) ships ``eval_single_anndata.py`` as a
*script* at the repository root, and the PyPI packaging (``uce-model``) moves
it to ``uce.eval_single_anndata`` with a zero-argument ``main()`` that parses
``sys.argv`` itself. Neither exposes the two names Biomni imports, and the
upstream script cannot be imported at all because it does ``from evaluate
import AnndataProcessor`` — a sibling module that only exists inside the repo
checkout.

This module is the port: it re-exports the upstream parser and the upstream
``AnndataProcessor`` and adds the two callables with the signatures Biomni
expects. The heavy lifting (model loading, embeddings) stays in upstream
``uce-model``.
"""

from __future__ import annotations

import argparse
from typing import Any, Sequence

from uce.eval_single_anndata import parser as _upstream_parser
from uce.evaluate import AnndataProcessor

__all__ = ["main", "parse_args_uce", "parser", "AnndataProcessor"]


def parse_args_uce(argv: Sequence[str] | None = None) -> argparse.Namespace:
    """Parse UCE command-line arguments.

    Mirrors the upstream ``parser`` (the same object the
    ``uce-eval-single-anndata`` console script uses) but accepts an explicit
    argument list, which is what Biomni's tool does.
    """
    if argv is not None:
        argv = [str(a) for a in argv]
    return _upstream_parser.parse_args(argv)


def main(args: argparse.Namespace, accelerator: Any = None) -> None:
    """Run the UCE embedding pipeline for an already-parsed set of arguments.

    Equivalent to the upstream ``main()`` body, but taking the parsed
    arguments and an ``accelerate.Accelerator`` instead of reading
    ``sys.argv`` and building its own accelerator.
    """
    if accelerator is None:
        from accelerate import Accelerator

        accelerator = Accelerator(project_dir=args.dir)

    processor = AnndataProcessor(args, accelerator)
    processor.preprocess_anndata()
    processor.generate_idxs()
    processor.run_evaluation()


# Expose the upstream parser so callers can inspect or extend the CLI.
parser = _upstream_parser
