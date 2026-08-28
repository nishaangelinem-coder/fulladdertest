"""
agentic_journal
===============

A multi-agent system that turns a research *idea* plus the evidence sitting in a
repository into a manuscript targeted at a Q1 journal.

The package is deliberately dependency-light: only ``anthropic`` is required for
live runs, and nothing at all is required to run the pipeline in offline mode
(useful for CI, dry runs and inspecting the orchestration without spending
tokens).

Entry point: ``python -m agentic_journal run --idea agentic_journal/ideas/<spec>.yaml``
"""

__version__ = "1.0.0"

__all__ = ["__version__"]
