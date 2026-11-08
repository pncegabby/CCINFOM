import os
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

load_dotenv()

# Establish connection to mySQL URL
engine = create_engine(
    os.environ.get('DATABASE_URL'),
    pool_recycle=3600,
    pool_pre_ping=True
)