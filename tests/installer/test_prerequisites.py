import os
import subprocess
import sys

import pytest

SETUP = os.path.join(os.environ["ROWBIT_ROOT"], "scripts", "setup-toolchain.sh")
on_macos = sys.platform == "darwin"


def run_setup(path):
    return subprocess.run(["/bin/bash", SETUP], env={"PATH": path, "HOME": os.environ["HOME"]},
                          capture_output=True, text=True)


def path_without(tmp_path, missing):
    """A PATH with everything from /usr/bin and /bin except the tool named `missing`."""
    for directory in ("/usr/bin", "/bin"):
        for name in os.listdir(directory):
            link = tmp_path / name
            if name != missing and not link.exists():
                link.symlink_to(os.path.join(directory, name))
    return str(tmp_path)


@pytest.mark.skipif(not on_macos, reason="Homebrew is macOS only")
def test_stops_when_homebrew_missing():
    result = run_setup("/usr/bin:/bin")
    assert result.returncode == 1
    assert "error: Homebrew not found" in result.stderr


@pytest.mark.skipif(not on_macos, reason="Nix is macOS only")
def test_stops_when_nix_missing():
    result = run_setup("/opt/homebrew/bin:/usr/bin:/bin")
    assert result.returncode == 1
    assert "error: Nix not found" in result.stderr


@pytest.mark.skipif(on_macos, reason="Linux build tools")
@pytest.mark.parametrize("tool", ["ninja", "g++"])
def test_stops_when_build_tool_missing(tmp_path, tool):
    result = run_setup(path_without(tmp_path, tool))
    assert result.returncode == 1
    assert f"error: {tool} not found" in result.stderr
