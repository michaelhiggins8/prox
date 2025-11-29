from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from io import BytesIO, StringIO
import csv

template_router = APIRouter()


@template_router.get("/template")
async def download_template():
    """
    Download a CSV template file with the required format for scraping.
    
    Returns:
        StreamingResponse: CSV file with sample data
    """
    # Create CSV content with headers and sample data
    output = StringIO()
    writer = csv.writer(output)
    
    # Write header
    writer.writerow(['products', 'address'])
    '''
    # Write sample data
    writer.writerow(['milk', '1637 Virginia Avenue, Charlottesville, VA 22903'])
    writer.writerow(['bread', '1637 Virginia Avenue, Charlottesville, VA 22903'])
    writer.writerow(['eggs', '2903 Lincoln Blvd, Santa Monica, CA 90405'])
    '''
    # Get CSV content
    csv_content = output.getvalue()
    output.close()
    
    # Create response
    response = StreamingResponse(
        BytesIO(csv_content.encode('utf-8')),
        media_type='text/csv',
        headers={'Content-Disposition': 'attachment; filename=grocery_scraper_template.csv'}
    )
    
    return response

