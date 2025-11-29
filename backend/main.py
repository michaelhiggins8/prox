from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from scrape import scrape_router
from template import template_router
from frontend_stuff.get_scheduled_tasks import scheduled_tasks_router
from frontend_stuff.add_scheduled_task import add_scheduled_task_router
from frontend_stuff.delete_scheduled_task import delete_scheduled_task_router

app = FastAPI()

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(scrape_router)
app.include_router(template_router)
app.include_router(scheduled_tasks_router)
app.include_router(add_scheduled_task_router)
app.include_router(delete_scheduled_task_router)


@app.get("/")
def read_root():
    return {"message": "Instacart Scraper FastAPI"}
