"""Process-local fix for Beam remote separators on Windows; config stays untouched."""
import posixpath
from beta9.multipart import RemotePath
from beam.cli.main import cli

RemotePath.path = property(lambda self: posixpath.join(self.volume_name, self.volume_path.replace('\\', '/')))
RemotePath.__truediv__ = lambda self, other: RemotePath(self.scheme, self.volume_name, posixpath.join(self.volume_path, other if isinstance(other, str) else other.volume_path), other.is_dir if isinstance(other, RemotePath) else self.is_dir)
if __name__ == '__main__': cli()
