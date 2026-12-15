import os
from app import create_app

os.environ.setdefault("DATABASE_URL", "sqlite:///academy.db")
app = create_app(local=True)
