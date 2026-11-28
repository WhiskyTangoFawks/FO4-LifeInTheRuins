"""Runs Faction Paintjobs' cleanup script: a build step runs only a script in its own source folder."""
import runpy
from pathlib import Path

runpy.run_path(str(Path(__file__).resolve().parents[1] / 'Faction Paintjobs' / 'cleanup.py'), run_name='__main__')
