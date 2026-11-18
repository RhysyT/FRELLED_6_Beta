"""Resolve animation helpers beside either the source or installed viewer."""
from importlib import import_module


def __getattr__(name):
    if name not in {'recipe', 'client', 'standalone'}:
        raise AttributeError(name)
    parent = __package__.rpartition('.')[0]
    package = parent + '.frelled_animation' if parent else 'frelled_animation'
    module = import_module(package + '.' + name)
    globals()[name] = module
    return module
