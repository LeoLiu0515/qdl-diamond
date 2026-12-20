from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version(__package__)
except PackageNotFoundError:
    # Run straight from the source folder (PYTHONPATH=src) on a computer where qdlutils is not installed
    __version__ = 'unknown'
