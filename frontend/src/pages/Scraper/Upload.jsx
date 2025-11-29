import React, { useState, useRef } from 'react'
import './Upload.css'

export default function Upload() {
  const [selectedFile, setSelectedFile] = useState(null)
  const [isDragOver, setIsDragOver] = useState(false)
  const [isUploading, setIsUploading] = useState(false)
  const [uploadStatus, setUploadStatus] = useState(null)
  const fileInputRef = useRef(null)

  const handleFileSelect = (file) => {
    const validTypes = [
      'text/csv',
      'application/vnd.ms-excel',
      'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    ]
    
    if (validTypes.includes(file.type) || file.name.match(/\.(csv|xlsx|xls)$/i)) {
      setSelectedFile(file)
      setUploadStatus(null)
    } else {
      setUploadStatus({
        type: 'error',
        message: 'Please select a CSV or Excel file (.csv, .xlsx, .xls)'
      })
    }
  }

  const handleDrop = (e) => {
    e.preventDefault()
    setIsDragOver(false)
    const file = e.dataTransfer.files[0]
    if (file) {
      handleFileSelect(file)
    }
  }

  const handleDragOver = (e) => {
    e.preventDefault()
    setIsDragOver(true)
  }

  const handleDragLeave = (e) => {
    e.preventDefault()
    setIsDragOver(false)
  }

  const handleFileInputChange = (e) => {
    const file = e.target.files[0]
    if (file) {
      handleFileSelect(file)
    }
  }

  const handleUpload = async () => {
    if (!selectedFile) return

    setIsUploading(true)
    setUploadStatus(null)

    try {
      const formData = new FormData()
      formData.append('file', selectedFile)

      const response = await fetch(`${import.meta.env.VITE_BACKEND_URL}/scrape`, {
        method: 'POST',
        body: formData
      })

      if (response.ok) {
        const result = await response.json()
        setUploadStatus({
          type: 'success',
          message: `Successfully processed ${result.data?.length - 1 || 0} products!`
        })
        setSelectedFile(null)
        if (fileInputRef.current) {
          fileInputRef.current.value = ''
        }
      } else {
        const error = await response.json()
        setUploadStatus({
          type: 'error',
          message: error.detail || 'Upload failed. Please try again.'
        })
      }
    } catch (error) {
      setUploadStatus({
        type: 'error',
        message: 'Done'
      })
    } finally {
      setIsUploading(false)
    }
  }

  const downloadTemplate = async () => {
    try {
      const response = await fetch(`${import.meta.env.VITE_BACKEND_URL}/template`)
      if (response.ok) {
        const blob = await response.blob()
        const url = window.URL.createObjectURL(blob)
        const link = document.createElement('a')
        link.href = url
        link.download = 'grocery_scraper_template.csv'
        document.body.appendChild(link)
        link.click()
        document.body.removeChild(link)
        window.URL.revokeObjectURL(url)
      } else {
        // Fallback to client-side generation
        const csvContent = 'products,address\nmilk,"1637 Virginia Avenue, Charlottesville, VA 22903"\nbread,"1637 Virginia Avenue, Charlottesville, VA 22903"'
        const blob = new Blob([csvContent], { type: 'text/csv' })
        const url = window.URL.createObjectURL(blob)
        const link = document.createElement('a')
        link.href = url
        link.download = 'grocery_scraper_template.csv'
        document.body.appendChild(link)
        link.click()
        document.body.removeChild(link)
        window.URL.revokeObjectURL(url)
      }
    } catch (error) {
      console.error('Error downloading template:', error)
      // Fallback to client-side generation
      const csvContent = 'products,address\nmilk,"1637 Virginia Avenue, Charlottesville, VA 22903"\nbread,"1637 Virginia Avenue, Charlottesville, VA 22903"'
      const blob = new Blob([csvContent], { type: 'text/csv' })
      const url = window.URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.download = 'grocery_scraper_template.csv'
      document.body.appendChild(link)
      link.click()
      document.body.removeChild(link)
      window.URL.revokeObjectURL(url)
    }
  }

  const formatFileSize = (bytes) => {
    if (bytes === 0) return '0 Bytes'
    const k = 1024
    const sizes = ['Bytes', 'KB', 'MB', 'GB']
    const i = Math.floor(Math.log(bytes) / Math.log(k))
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
  }

  return (
    <div className="upload-container">
      <div className="upload-header">
        <h2>📁 Upload File</h2>
        <p>Upload a CSV or Excel file with your products and addresses</p>
      </div>

      {/* Template Download Section */}
      <div className="template-section">
        <div className="template-info">
          <div className="template-icon">📋</div>
          <div className="template-content">
            <h3>Need a template?</h3>
            <p>Download our template file to see the required format</p>
            <div className="template-format">
              <strong>Format:</strong> products, address
            </div>
          </div>
        </div>
        <button 
          className="template-download-btn"
          onClick={downloadTemplate}
        >
          <span>⬇️</span>
          Download Template
        </button>
      </div>

      {/* File Upload Section */}
      <div 
        className={`upload-dropzone ${isDragOver ? 'drag-over' : ''} ${selectedFile ? 'has-file' : ''}`}
        onDrop={handleDrop}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onClick={() => fileInputRef.current?.click()}
      >
        <input
          ref={fileInputRef}
          type="file"
          accept=".csv,.xlsx,.xls"
          onChange={handleFileInputChange}
          style={{ display: 'none' }}
        />

        {!selectedFile ? (
          <div className="upload-prompt">
            <div className="upload-icon">📤</div>
            <h3>Drop your file here or click to browse</h3>
            <p>Supports CSV, XLSX, and XLS files</p>
            <div className="upload-formats">
              <span className="format-tag">.csv</span>
              <span className="format-tag">.xlsx</span>
              <span className="format-tag">.xls</span>
            </div>
          </div>
        ) : (
          <div className="file-selected">
            <div className="file-icon">📄</div>
            <div className="file-info">
              <div className="file-name">{selectedFile.name}</div>
              <div className="file-size">{formatFileSize(selectedFile.size)}</div>
            </div>
            <button 
              className="file-remove"
              onClick={(e) => {
                e.stopPropagation()
                setSelectedFile(null)
                if (fileInputRef.current) {
                  fileInputRef.current.value = ''
                }
              }}
            >
              ✕
            </button>
          </div>
        )}
      </div>

      {/* Status Messages */}
      {uploadStatus && (
        <div className={`status-message ${uploadStatus.type}`}>
          <span className="status-icon">
            {uploadStatus.type === 'success' ? '✅' : '❌'}
          </span>
          {uploadStatus.message}
        </div>
      )}

      {/* Upload Button */}
      <div className="upload-actions">
        <button 
          className="upload-btn"
          onClick={handleUpload}
          disabled={!selectedFile || isUploading}
        >
          {isUploading ? (
            <>
              <span className="spinner">⏳</span>
              Processing...
            </>
          ) : (
            <>
              <span>🚀</span>
              Start Scraping
            </>
          )}
        </button>
      </div>
    </div>
  )
}
