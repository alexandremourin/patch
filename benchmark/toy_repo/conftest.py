"""Make the toykit package importable no matter the working directory."""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
