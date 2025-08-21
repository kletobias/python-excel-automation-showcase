import hydra
from omegaconf import DictConfig
from pathlib import Path
import os
import sys
import logging
from log_utils import setup_logging, handle_exception


def make_path(path: str) -> None:
    """Create the path from the input"""
    path = Path(path)
    if path.exists():
        logging.warning(f"Path {str(path)} already exists. Skipping creation.")
    else:
        path.mkdir(parents=True, exist_ok=True)
        logging.debug(f"Created new path: {str(path)}")


@hydra.main(version_base=None, config_path="../../configs", config_name="config")
def main(cfg: DictConfig) -> None:
    # Resolve the configuration
    verbose = cfg.verbose
    export_name = cfg.exportName
    zipFile = cfg.zipFile
    zip_file_path = Path(cfg.paths.zipSourceDir) / zipFile
    paths_to_create = cfg.paths.values()
    for path in paths_to_create:
        make_path(path)


if __name__ == "__main__":
    root_dir = os.getenv("HOME") + "/.local/chat-exports"
    setup_logging(root_dir, "create-new-export-dirs", "DEBUG", False)
    sys.excepthook = handle_exception
    main()
