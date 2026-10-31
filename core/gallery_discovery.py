"""Read-only discovery of images in Android shared storage."""

import os
from pathlib import Path


class GalleryDiscovery:
    """Discover image files without modifying or opening them."""

    IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}

    def __init__(self, shared_storage=None, max_results=500):
        self.shared_storage = Path(
            shared_storage or (Path.home() / "storage" / "shared")
        ).expanduser()
        self.max_results = max(1, min(int(max_results), 5000))

    def discover(self):
        """Return image paths and basic metadata from DCIM and Pictures."""
        report = {
            "service": "gallery_discovery",
            "mode": "READ_ONLY",
            "status": "DISCOVERY_COMPLETE",
            "available": self.shared_storage.is_dir(),
            "images": [],
            "scanned_directories": [],
            "errors": [],
            "truncated": False,
        }

        if not report["available"]:
            report["status"] = "UNAVAILABLE"
            report["errors"].append("Shared storage directory is unavailable.")
            return report

        for folder_name in ("DCIM", "Pictures"):
            root = self.shared_storage / folder_name

            if not root.is_dir():
                continue

            report["scanned_directories"].append(str(root))

            for current, directories, filenames in os.walk(
                root, followlinks=False
            ):
                directories[:] = sorted(
                    name for name in directories
                    if not name.startswith(".")
                    and not (Path(current) / name).is_symlink()
                )

                for filename in sorted(filenames):
                    if filename.startswith("."):
                        continue

                    path = Path(current) / filename
                    if path.suffix.lower() not in self.IMAGE_EXTENSIONS:
                        continue

                    try:
                        if path.is_symlink() or not path.is_file():
                            continue

                        details = path.stat()
                        report["images"].append({
                            "path": str(path),
                            "name": path.name,
                            "size_bytes": details.st_size,
                            "extension": path.suffix.lower(),
                        })

                    except OSError as error:
                        report["errors"].append(
                            f"{path.name}: {type(error).__name__}"
                        )

                    if len(report["images"]) >= self.max_results:
                        report["truncated"] = True
                        break

                if report["truncated"]:
                    break

            if report["truncated"]:
                break

        if report["errors"]:
            report["status"] = "DISCOVERED_WITH_WARNINGS"

        return report

    def health_check(self):
        """Report availability without scanning image contents."""
        return {
            "service": self.__class__.__name__,
            "available": self.shared_storage.is_dir(),
            "mode": "READ_ONLY",
        }
