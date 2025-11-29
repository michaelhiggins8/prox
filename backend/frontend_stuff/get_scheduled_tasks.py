from fastapi import APIRouter, HTTPException
from psycopg2.extras import RealDictCursor
import psycopg2
import os
from dotenv import load_dotenv

# Load environment variables (including DATABASE_URL)
load_dotenv(override=True)

scheduled_tasks_router = APIRouter()


@scheduled_tasks_router.get("/scheduled-tasks")
def get_scheduled_tasks():
    """
    Return all rows from the scraper_instructions table.
    """
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise HTTPException(status_code=500, detail="DATABASE_URL is not configured")

    try:
        conn = psycopg2.connect(database_url)
        try:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(
                    """
                    SELECT id, created_at, product, address
                    FROM scraper_instructions
                    ORDER BY created_at DESC
                    """
                )
                rows = cur.fetchall()
        finally:
            conn.close()

        # RealDictCursor already gives dicts, which FastAPI can serialize to JSON
        return rows

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error fetching scheduled tasks: {str(e)}",
        )

