# Grocery Store Scraper Frontend

A modern React frontend for the grocery store scraper system that allows users to upload files or manually enter products and addresses for scraping multiple grocery store websites.

## Features

### 🔄 Two Input Methods
- **Upload Mode**: Upload CSV or Excel files with products and addresses
- **Enter Mode**: Manually enter products and addresses through the UI

### 📁 Upload Component
- Drag & drop file upload
- Support for CSV, XLSX, and XLS files
- Template file download
- File validation and error handling
- Real-time upload progress

### ✏️ Enter Component  
- Add unlimited products manually
- Global address option (use same address for all products)
- Dynamic form with add/remove functionality
- Input validation
- Auto-generates CSV file for backend processing

### 🎨 Modern UI/UX
- Clean, modern design inspired by the provided mockup
- Responsive layout for mobile and desktop
- Sidebar navigation between modes
- Progress indicators
- Status messages and error handling
- Smooth animations and transitions

## File Format

The system expects files with the following schema:

```csv
products,address
milk,"1637 Virginia Avenue, Charlottesville, VA 22903"
bread,"1637 Virginia Avenue, Charlottesville, VA 22903"
eggs,"2903 Lincoln Blvd, Santa Monica, CA 90405"
```

## Setup Instructions

### Prerequisites
- Node.js (v16 or higher)
- Backend server running on port 8000

### Installation
1. Navigate to the frontend directory:
   ```bash
   cd frontend
   ```

2. Install dependencies:
   ```bash
   npm install
   ```

3. Start the development server:
   ```bash
   npm run dev
   ```

4. Open your browser to `http://localhost:5173`

### Backend Integration
The frontend is configured to proxy API requests to `http://localhost:8000`. Make sure your backend server is running:

```bash
cd backend
# Activate virtual environment if needed
# source venv/bin/activate  # On Windows: venv\Scripts\activate
uvicorn main:app --reload
```

## API Endpoints

### POST /api/scrape
Uploads a file (CSV or Excel) for processing and scraping.

**Request**: Multipart form data with file
**Response**: JSON with processing results

### GET /api/template
Downloads a CSV template file with the correct format.

**Response**: CSV file download

## Component Structure

```
src/pages/Scraper/
├── Scraper.jsx          # Main component with sidebar navigation
├── Scraper.css          # Main component styles
├── Upload.jsx           # File upload component
├── Upload.css           # Upload component styles
├── Enter.jsx            # Manual entry component
└── Enter.css            # Enter component styles
```

## Key Features Implemented

✅ **Sidebar Navigation**: Switch between Upload and Enter modes
✅ **File Upload**: Drag & drop with validation for CSV/Excel files
✅ **Template Download**: Download properly formatted template file
✅ **Manual Entry**: Dynamic form for adding products and addresses
✅ **Global Address**: Option to use same address for all products
✅ **Form Validation**: Client-side validation with error messages
✅ **Responsive Design**: Works on mobile and desktop
✅ **Status Feedback**: Success/error messages for all operations
✅ **Backend Integration**: Proper API calls to scraping endpoints

## Usage

### Upload Mode
1. Click "Upload File" in the sidebar
2. Download template if needed
3. Upload your CSV or Excel file
4. Click "Start Scraping" to process

### Enter Mode
1. Click "Enter Manually" in the sidebar
2. Toggle "Use same address for all products" if desired
3. Add products and addresses
4. Click "Add Another Product" for more entries
5. Click "Start Scraping" to process

The system will automatically create a properly formatted file and send it to the backend for processing across multiple grocery store websites (Instacart, Trader Joe's, Walmart, Kroger, Target).
