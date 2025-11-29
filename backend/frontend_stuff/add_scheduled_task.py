from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from psycopg2.extras import RealDictCursor
import psycopg2
import os
from dotenv import load_dotenv

# Load environment variables (including DATABASE_URL)
load_dotenv(override=True)

add_scheduled_task_router = APIRouter()


class ScheduledTaskRequest(BaseModel):
    product: str
    address: str


@add_scheduled_task_router.post("/scheduled-tasks")
def add_scheduled_task(task: ScheduledTaskRequest):
    """
    Add a new entry to the scraper_instructions table.
    Takes product and address from the request body.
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
                    INSERT INTO scraper_instructions (product, address)
                    VALUES (%s, %s)
                    RETURNING id, created_at, product, address
                    """,
                    (task.product, task.address)
                )
                new_row = cur.fetchone()
                conn.commit()
        finally:
            conn.close()

        # RealDictCursor already gives a dict, which FastAPI can serialize to JSON
        return new_row

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error adding scheduled task: {str(e)}",
        )

