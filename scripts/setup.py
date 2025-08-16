"""Setup script for mcp-windows-vision with Rust binary building."""

import os
import subprocess
import sys
from pathlib import Path

from setuptools import setup
from setuptools.command.build_ext import build_ext
from setuptools.command.build_py import build_py
from setuptools.command.develop import develop


class BuildRustHelper(build_ext):
    """Custom command to build the Rust helper binary."""
    
    def run(self):
        """Build the Rust helper binary."""
        print("Building Rust helper binary...")
        
        # Build the Rust helper
        rust_dir = Path(__file__).parent.parent / "rust_helper"
        target_dir = rust_dir / "target" / "release"
        
        if not rust_dir.exists():
            raise RuntimeError("rust_helper directory not found")
            
        # Run cargo build --release
        env = os.environ.copy()
        env["CARGO_TARGET_DIR"] = str(target_dir.parent)
        
        try:
            subprocess.run(
                ["cargo", "build", "--release"],
                cwd=rust_dir,
                env=env,
                check=True,
            )
        except subprocess.CalledProcessError as e:
            raise RuntimeError(f"Failed to build Rust helper: {e}")
        except FileNotFoundError:
            raise RuntimeError(
                "Cargo not found. Please install Rust and Cargo from https://rustup.rs/"
            )
            
        # Copy the binary to the package directory
        helper_exe = target_dir / "helper.exe"
        if not helper_exe.exists():
            raise RuntimeError(f"Helper binary not found at {helper_exe}")
            
        package_dir = Path(__file__).parent.parent / "src_py" / "mcp_windows_vision" / "_vendor" / "helper"
        package_dir.mkdir(parents=True, exist_ok=True)
        
        destination = package_dir / "helper.exe"
        print(f"Copying {helper_exe} to {destination}")
        
        import shutil
        shutil.copy2(helper_exe, destination)
        
        super().run()


class BuildPyWithRust(build_py):
    """Custom build_py that builds Rust first."""
    
    def run(self):
        """Run build_py with Rust helper."""
        self.run_command("build_ext")
        super().run()


class DevelopWithRust(develop):
    """Custom develop that builds Rust first."""
    
    def run(self):
        """Run develop with Rust helper."""
        self.run_command("build_ext")
        super().run()


if __name__ == "__main__":
    setup(
        cmdclass={
            "build_ext": BuildRustHelper,
            "build_py": BuildPyWithRust,
            "develop": DevelopWithRust,
        },
    )