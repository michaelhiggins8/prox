from fastapi import APIRouter, HTTPException
from psycopg2.extras import RealDictCursor
import psycopg2
import os
from dotenv import load_dotenv

# Load environment variables (including DATABASE_URL)
load_dotenv(override=True)

delete_scheduled_task_router = APIRouter()


@delete_scheduled_task_router.delete("/scheduled-tasks/{id}")
def delete_scheduled_task(id: int):
    """
    Delete a scheduled task from the scraper_instructions table by ID.
    """
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise HTTPException(status_code=500, detail="DATABASE_URL is not configured")

    try:
        conn = psycopg2.connect(database_url)
        try:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                # First check if the task exists
                cur.execute(
                    """
                    SELECT id FROM scraper_instructions
                    WHERE id = %s
                    """,
                    (id,)
                )
                existing_task = cur.fetchone()
                
                if not existing_task:
                    raise HTTPException(
                        status_code=404,
                        detail=f"Scheduled task with id {id} not found"
                    )
                
                # Delete the task
                cur.execute(
                    """
                    DELETE FROM scraper_instructions
                    WHERE id = %s
                    """,
                    (id,)
                )
                conn.commit()
        finally:
            conn.close()

        return {"message": f"Scheduled task with id {id} deleted successfully"}

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error deleting scheduled task: {str(e)}",
        )

