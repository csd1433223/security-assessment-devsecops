"""只允许课程夹具或显式允许目录内的本地源码；不枚举宿主机。"""

from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path


class SourcePolicyError(ValueError):
    pass


@dataclass(frozen=True)
class SourceManifest:
    file_count: int
    size_bytes: int
    fingerprint: str


def _manifest(root: Path) -> SourceManifest:
    digest = sha256(); count = 0; total_size = 0
    for item in sorted(path for path in root.rglob("*") if path.is_file()):
        relative = item.relative_to(root).as_posix().encode("utf-8")
        content = item.read_bytes()
        digest.update(relative); digest.update(b"\0"); digest.update(content)
        count += 1; total_size += len(content)
    return SourceManifest(file_count=count, size_bytes=total_size, fingerprint=digest.hexdigest())


def validate_authorized_source(source_type: str, source_ref: str, allowed_root: Path) -> SourceManifest:
    """返回脱敏清单；realpath 检查同时阻断路径穿越和软链接逃逸。"""
    root = allowed_root.resolve(strict=True)
    if source_type == "demo_source" and source_ref == "demo_source":
        return _manifest(root)
    if source_type != "local_path": raise SourcePolicyError("source_not_registered")
    candidate = Path(source_ref).expanduser().resolve(strict=True)
    if not candidate.is_dir(): raise SourcePolicyError("source_path_not_directory")
    if candidate != root and root not in candidate.parents: raise SourcePolicyError("source_path_outside_allowed_root")
    return _manifest(candidate)
