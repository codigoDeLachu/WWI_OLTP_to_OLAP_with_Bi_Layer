from dotenv import load_dotenv
import os
from sqlalchemy import create_engine

load_dotenv()

def create_db_connection(db_name):
    try:
        engine = create_engine(
            f"mssql+pymssql://{os.getenv('DB_USER')}:{os.getenv('DB_PASSWORD')}"
            f"@{os.getenv('DB_HOST')}:{os.getenv('DB_PORT')}/{db_name}"
        )
        print(f"Connected to: {db_name}")
        return engine
    except Exception as e:
        print(f"Error connecting to {db_name}: {e}")
        return None


source_engine = create_db_connection('WideWorldImporters')
target_engine = create_db_connection('WideWorldImportersDW')