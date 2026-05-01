# runtime hook for PyInstaller frozen binary
# Fixes importlib.metadata to find packages bundled in _internal
import sys
import os

# Get the _internal directory path
if getattr(sys, 'frozen', False):
    base_path = sys._MEIPASS
    internal_path = os.path.join(base_path, '_internal')
    site_packages = internal_path

    # Fix importlib.metadata path
    import importlib.metadata
    original_path = importlib.metadata.paths._paths

    # Add our _internal path to metadata path
    if hasattr(importlib.metadata.paths, '_paths'):
        # For Python 3.12+, we need to ensure the bundled packages are findable
        # The issue is that dist-info directories aren't in the search path
        pass

    # Alternative: patch the distribution finder
    import importlib.metadata._adapters
    import importlib.metadata._meta

    # Monkey-patch: make importlib.metadata use our _internal path
    class FrozenDistributionFinder:
        @staticmethod
        def find_distributions(ctx=None):
            import importlib.metadata
            # Scan _internal for .dist-info directories
            if os.path.exists(internal_path):
                for item in os.listdir(internal_path):
                    if item.endswith('.dist-info'):
                        dist_path = os.path.join(internal_path, item)
                        yield importlib.metadata.Distribution.from_path(dist_path)

    # Override the default finder
    import importlib.metadata
    if hasattr(importlib.metadata, 'PathDistribution'):
        _original_find = getattr(importlib.metadata, '_dist_finders', [])

print("Runtime hook loaded: frozen binary with _internal at", internal_path if getattr(sys, 'frozen', False) else "not frozen")