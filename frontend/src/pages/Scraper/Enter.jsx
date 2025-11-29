import React, { useState } from 'react'
import './Enter.css'

export default function Enter() {
  const [products, setProducts] = useState([{ product: '', address: '' }])
  const [useGlobalAddress, setUseGlobalAddress] = useState(false)
  const [globalAddress, setGlobalAddress] = useState('')
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [submitStatus, setSubmitStatus] = useState(null)

  const addProduct = () => {
    setProducts([...products, { product: '', address: useGlobalAddress ? globalAddress : '' }])
  }

  const removeProduct = (index) => {
    if (products.length > 1) {
      setProducts(products.filter((_, i) => i !== index))
    }
  }

  const updateProduct = (index, field, value) => {
    const updatedProducts = [...products]
    updatedProducts[index][field] = value
    setProducts(updatedProducts)
  }

  const toggleGlobalAddress = () => {
    const newUseGlobal = !useGlobalAddress
    setUseGlobalAddress(newUseGlobal)
    
    if (newUseGlobal && globalAddress) {
      // Apply global address to all products
      setProducts(products.map(p => ({ ...p, address: globalAddress })))
    }
  }

  const updateGlobalAddress = (value) => {
    setGlobalAddress(value)
    if (useGlobalAddress) {
      // Update all product addresses
      setProducts(products.map(p => ({ ...p, address: value })))
    }
  }

  const createAndSubmitFile = async () => {
    // Validate data
    const validProducts = products.filter(p => p.product.trim() && p.address.trim())
    
    if (validProducts.length === 0) {
      setSubmitStatus({
        type: 'error',
        message: 'Please add at least one product with an address'
      })
      return
    }

    setIsSubmitting(true)
    setSubmitStatus(null)

    try {
      // Create CSV content
      const csvHeader = 'products,address'
      const csvRows = validProducts.map(p => `"${p.product}","${p.address}"`)
      const csvContent = [csvHeader, ...csvRows].join('\n')

      // Create a file blob for submission
      const blob = new Blob([csvContent], { type: 'text/csv' })
      const file = new File([blob], 'manual_entry.csv', { type: 'text/csv' })

      // Submit to backend
      const formData = new FormData()
      formData.append('file', file)


      
      const response = await fetch(`${import.meta.env.VITE_BACKEND_URL}/scrape`, {
        method: 'POST',
        body: formData
      })

      if (response.ok) {
        const result = await response.json()
        setSubmitStatus({
          type: 'success',
          message: `Successfully processed ${validProducts.length} products!`
        })
        // Reset form
        setProducts([{ product: '', address: '' }])
        setGlobalAddress('')
        setUseGlobalAddress(false)
      } else {
        const error = await response.json()
        setSubmitStatus({
          type: 'error',
          message: error.detail || 'Submission failed. Please try again.'
        })
      }
    } catch (error) {
      setSubmitStatus({
        type: 'error',
        message: 'Network error. Please check your connection and try again.'
      })
    } finally {
      setIsSubmitting(false)
    }
  }

  const isFormValid = products.some(p => p.product.trim() && p.address.trim())

  return (
    <div className="enter-container">
      <div className="enter-header">
        <h2>✏️ Enter Manually</h2>
        <p>Add products and addresses manually for scraping</p>
      </div>

      {/* Global Address Option */}
      <div className="global-address-section">
        <div className="global-address-toggle">
          <label className="toggle-container">
            <input
              type="checkbox"
              checked={useGlobalAddress}
              onChange={toggleGlobalAddress}
            />
            <span className="toggle-slider"></span>
            <span className="toggle-label">Use same address for all products</span>
          </label>
        </div>

        {useGlobalAddress && (
          <div className="global-address-input">
            <label className="input-label">
              <span className="label-text">📍 Global Address</span>
              <input
                type="text"
                value={globalAddress}
                onChange={(e) => updateGlobalAddress(e.target.value)}
                placeholder="Enter address for all products..."
                className="address-input global"
              />
            </label>
          </div>
        )}
      </div>

      {/* Products List */}
      <div className="products-section">
        <div className="products-header">
          <h3>🛒 Products</h3>
          <span className="products-count">{products.length} item{products.length !== 1 ? 's' : ''}</span>
        </div>

        <div className="products-list">
          {products.map((product, index) => (
            <div key={index} className="product-row">
              <div className="product-number">{index + 1}</div>
              
              <div className="product-inputs">
                <div className="input-group">
                  <label className="input-label">
                    <span className="label-text">🥛 Product</span>
                    <input
                      type="text"
                      value={product.product}
                      onChange={(e) => updateProduct(index, 'product', e.target.value)}
                      placeholder="e.g., milk, bread, eggs..."
                      className="product-input"
                    />
                  </label>
                </div>

                {!useGlobalAddress && (
                  <div className="input-group">
                    <label className="input-label">
                      <span className="label-text">📍 Address</span>
                      <input
                        type="text"
                        value={product.address}
                        onChange={(e) => updateProduct(index, 'address', e.target.value)}
                        placeholder="e.g., 1637 Virginia Avenue, Charlottesville, VA 22903"
                        className="address-input"
                      />
                    </label>
                  </div>
                )}
              </div>

              {products.length > 1 && (
                <button
                  className="remove-product-btn"
                  onClick={() => removeProduct(index)}
                  title="Remove product"
                >
                  🗑️
                </button>
              )}
            </div>
          ))}
        </div>

        <button className="add-product-btn" onClick={addProduct}>
          <span>➕</span>
          Add Another Product
        </button>
      </div>

      {/* Status Messages */}
      {submitStatus && (
        <div className={`status-message ${submitStatus.type}`}>
          <span className="status-icon">
            {submitStatus.type === 'success' ? '✅' : '❌'}
          </span>
          {submitStatus.message}
        </div>
      )}

      {/* Submit Button */}
      <div className="submit-actions">
        <div className="submit-info">
          <p>This will submit your products for scraping</p>
        </div>
        <button 
          className="submit-btn"
          onClick={createAndSubmitFile}
          disabled={!isFormValid || isSubmitting}
        >
          {isSubmitting ? (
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
