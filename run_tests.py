#!/usr/bin/env python3
"""Test runner script for Echo Chamber Buster."""
import sys
import subprocess
from pathlib import Path


def run_tests(args=None):
    """Run pytest with given arguments."""
    cmd = ["pytest"]
    
    if args:
        cmd.extend(args)
    else:
        # Default arguments
        cmd.extend([
            "-v",
            "--cov=src",
            "--cov-report=term-missing",
            "--cov-report=html",
        ])
    
    print(f"Running: {' '.join(cmd)}")
    result = subprocess.run(cmd)
    return result.returncode


def main():
    """Main entry point."""
    # Change to project root
    project_root = Path(__file__).parent
    import os
    os.chdir(project_root)
    
    # Get arguments from command line
    args = sys.argv[1:] if len(sys.argv) > 1 else None
    
    # Run tests
    exit_code = run_tests(args)
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
