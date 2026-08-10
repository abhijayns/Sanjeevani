"""
Vercel Serverless Function Entry Point
Wraps the existing FastAPI app for Vercel's Python runtime.
"""

import sys
import os

# Add backend directory to Python path so imports work
backend_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend")
sys.path.insert(0, backend_dir)

# Import the FastAPI app from backend
from main import app

# Vercel's Python runtime automatically detects ASGI apps
# exported as `app` — no adapter needed.
