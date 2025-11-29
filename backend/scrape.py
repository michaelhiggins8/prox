from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from io import BytesIO, StringIO
import openpyxl
import csv
from instacart_scraper import run_instacart_scraper
import sys
sys.path.append("traderJoes")
sys.path.append("oxylabs")
from traderjoes_scraper import TraderJoesScraper, map_traderjoes_products_for_db, insert_items_to_db
from dotenv import load_dotenv
load_dotenv(override=True)  # Load environment variables
from return_items import fetch_combined_items

scrape_router = APIRouter()


async def process_file_input(file: UploadFile):
    """
    Process uploaded file (CSV or Excel) and return data as list of rows.
    
    Args:
        file: UploadFile object from FastAPI
        
    Returns:
        List of lists containing file data
        
    Raises:
        HTTPException: If file format is not supported
    """
    #1. accept excel or csv file
    data = []

    if file.filename.lower().endswith('.csv'):
        # Handle CSV files
        content = (await file.read()).decode('utf-8', errors='ignore')
        # Use csv.reader to properly handle quoted fields
        csv_reader = csv.reader(StringIO(content))
        for row in csv_reader:
            if any(cell.strip() for cell in row):  # Only add non-empty rows
                data.append([col.strip() for col in row])
    elif file.filename.lower().endswith(('.xlsx', '.xls')):
        # Handle Excel files
        content = await file.read()
        #workbook = openpyxl.load_workbook(BytesIO(content))
        workbook = openpyxl.load_workbook(BytesIO(content), data_only=True)
        sheet = workbook.active
        for row in sheet.iter_rows():
            row_data = [str(cell.value).strip() if cell.value is not None else "" for cell in row]
            print("row_data", row_data)
    
            if any(row_data):  # Only add non-empty rows
                data.append(row_data)
    else:
        raise HTTPException(status_code=400, detail="File must be CSV or Excel format (.csv, .xlsx, .xls)")
    
    return data


async def run_instacart_scraper_step(product: str, address: str):
    """
    Run instacart scraper for a product and address.
    
    Args:
        product: Product name to search for
        address: Address to search at
        
    Returns:
        Results from instacart scraper (may be None if error occurs)
    """
    #instacart scraper
    
    try:
        results = run_instacart_scraper(product, address,use_proxy=False,save_to_db=True)
        return results
    except Exception as e:
        print(f"Error in instacart scraper for product '{product}': {str(e)}")
        # Continue execution even if this fails
        return None


async def run_traderjoes_scraper_step(product: str, address: str):
    """
    Run trader joes scraper for a product and address.
    
    Args:
        product: Product name to search for
        address: Address to search at
    """
    #trader joes scraper
        
    extracted_zip = address.split()[-1] if address else "10001"

    scraper = TraderJoesScraper(use_proxy=False, headless=False)
    try:
        # Scrape products
        products = scraper.scrape(
            zip_code=extracted_zip,      
            search_query=product    
        )
        print("products", products)
        # Upload to database
        zip_code = extracted_zip  # Extract zip code used for scraping
        rows = map_traderjoes_products_for_db(products, zip_code_str=zip_code)
        insert_items_to_db(rows)
    finally:
        scraper.close()


async def run_oxylabs_scraper_step(product: str, address: str):
    """
    Run oxylabs scraper for a product and address.
    
    Args:
        product: Product name to search for
        address: Address to search at
        
    Returns:
        Combined results from oxylabs scraper (may be None if error occurs)
    """
    # oxylabs scraper

    try:
        extracted_zip = address.split()[-1] if address else "10001"
        print(f"Extracted zip code: '{extracted_zip}' from address: '{address}'")
        combined_results = await fetch_combined_items(product, zip_code=extracted_zip)
        print("Combined store results:", combined_results)
        return combined_results
    except Exception as e:
        print(f"Error in oxylabs scraper for product '{product}': {str(e)}")
        # Continue execution even if this fails
        return None

















# the route that does the scraping and uploads to the database

@scrape_router.post("/scrape")
async def scrape_product_post(file: UploadFile = File(...)):





    #1. accept excel or csv file
    data = await process_file_input(file)
    print("data", data)
    



    #2. run scrapers

    for i in range(1, len(data)):
        product = data[i][0]
        address = data[i][1]
        print("product", product, "address", address)
        
        #instacart scraper
        await run_instacart_scraper_step(product, address)
        
        #trader joes scraper
        await run_traderjoes_scraper_step(product, address)

        # oxylabs scrapers (walmart,kroger,target)
        await run_oxylabs_scraper_step(product, address)


    
    return {"data": data}