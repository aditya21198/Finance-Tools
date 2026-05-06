import os
import sys
from decimal import Decimal
import traceback
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, declarative_base

#Load env
load_dotenv()

# DB_USER = os.getenv("DB_USER")
# DB_PASS = os.getenv("DB_PASS")
# DB_HOST = os.getenv("DB_HOST")
# DB_PORT = os.getenv("DB_PORT")
# DB_NAME = os.getenv("DB_NAME")
# DB_LOGGER_NAME = os.getenv("DB_LOG_NAME")

# Global engine/session holder
ENGINES_ASI = {}
SESSIONS_ASI = {}
BASES_ASI = {}

ENGINES_ARBI = {}
SESSIONS_ARBI = {}
BASES_ARBI = {}

def get_company_env(company):
    if company == 'ASI':
        env_data = {
            "ASI_DB_HOST": os.getenv("ASI_DB_HOST"),
            "ASI_DB_PORT": os.getenv("ASI_DB_PORT"),
            "ASI_DB_USER": os.getenv("ASI_DB_USER"),
            "ASI_DB_PASS": os.getenv("ASI_DB_PASS"),
            "ASI_DB_NAME": os.getenv("ASI_DB_NAME"),
            "ASI_DB_LOG_NAME": os.getenv("ASI_DB_LOG_NAME")
        }
        return env_data
    if company == 'ARBI':
        env_data = {
            "ARBI_DB_HOST": os.getenv("ARBI_DB_HOST"),
            "ARBI_DB_PORT": os.getenv("ARBI_DB_PORT"),
            "ARBI_DB_USER": os.getenv("ARBI_DB_USER"),
            "ARBI_DB_PASS": os.getenv("ARBI_DB_PASS"),
            "ARBI_DB_NAME": os.getenv("ARBI_DB_NAME"),
            "ARBI_DB_LOG_NAME": os.getenv("ARBI_DB_LOG_NAME")
        }
        return env_data

def make_db_connection(is_logger=False,company=None):
    key = "logger" if is_logger else "main"
    company = company.strip().upper()
    if company == 'ASI':
        company = 'ASI'
        env_data = get_company_env(company)
        DB_USER = env_data[f"{company}_DB_USER"]
        DB_PASS = env_data[f"{company}_DB_PASS"]
        DB_HOST = env_data[f"{company}_DB_HOST"]
        DB_PORT = env_data[f"{company}_DB_PORT"]
        DB_NAME = env_data[f"{company}_DB_NAME"]
        DB_LOGGER_NAME = env_data[f"{company}_DB_LOG_NAME"]

        # return existing connection
        if key in SESSIONS_ASI:
            return SESSIONS_ASI[key], BASES_ASI[key]

        db_name = DB_LOGGER_NAME if is_logger else DB_NAME

        DATABASE_URL = (
            f"mysql+pymysql://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{db_name}"
        )

        engine = create_engine(
            DATABASE_URL,
            echo=False,
            pool_pre_ping=True
        )

        SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        Base = declarative_base()

        # Simpan global
        ENGINES_ASI[key] = engine
        SESSIONS_ASI[key] = SessionLocal
        BASES_ASI[key] = Base

        return SessionLocal, Base
    if company == 'ARBI':
        company = 'ARBI'
        env_data = get_company_env(company)
        DB_USER = env_data[f"{company}_DB_USER"]
        DB_PASS = env_data[f"{company}_DB_PASS"]
        DB_HOST = env_data[f"{company}_DB_HOST"]
        DB_PORT = env_data[f"{company}_DB_PORT"]
        DB_NAME = env_data[f"{company}_DB_NAME"]
        DB_LOGGER_NAME = env_data[f"{company}_DB_LOG_NAME"]

        # return existing connection
        if key in SESSIONS_ARBI:
            return SESSIONS_ARBI[key], BASES_ARBI[key]

        db_name = DB_LOGGER_NAME if is_logger else DB_NAME

        DATABASE_URL = (
            f"mysql+pymysql://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{db_name}"
        )

        engine = create_engine(
            DATABASE_URL,
            echo=False,
            pool_pre_ping=True
        )

        SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        Base = declarative_base()

        # Simpan global
        ENGINES_ARBI[key] = engine
        SESSIONS_ARBI[key] = SessionLocal
        BASES_ARBI[key] = Base

        return SessionLocal, Base

def execute_query_fetch(query: str, params: tuple = (), is_logger=False, company=None):
    company = company.strip().upper()
    if not company:
        company = 'ASI'
    SessionLocal, _ = make_db_connection(is_logger=is_logger,company=company)
    db = SessionLocal()

    try:
        # raw connection
        raw = db.connection().connection
        cursor = raw.cursor()

        cursor.execute(query, params)
        rows = cursor.fetchall()

        if not rows:
            return None

        columns = [col[0] for col in cursor.description]

        result_dict = [
            {
                col: float(val) if isinstance(val, Decimal) else val
                for col, val in zip(columns, row)
            }
            for row in rows
        ]

        cursor.close()
        return result_dict

    except Exception:
        print("DB Error:", traceback.format_exc())
        raise Exception(traceback.format_exc())

    finally:
        db.close()