import React, { useEffect, useState } from 'react'
import './Scheduled.css'

export default function Scheduled() {
  const [tasks, setTasks] = useState([])
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState(null)
  const [newProduct, setNewProduct] = useState('')
  const [newAddress, setNewAddress] = useState('')
  const [isAdding, setIsAdding] = useState(false)

  useEffect(() => {
    fetchScheduledTasks()
  }, [])

  const formatDate = (value) => {
    if (!value) return 'Unknown'
    try {
      const d = new Date(value)
      return d.toLocaleString(undefined, {
        year: 'numeric',
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
      })
    } catch {
      return value
    }
  }

  const fetchScheduledTasks = async () => {
    setIsLoading(true)
    setError(null)

    try {
      const response = await fetch(`${import.meta.env.VITE_BACKEND_URL}/scheduled-tasks`)
      console.log(response)
      
      if (!response.ok) {
        const data = await response.json().catch(() => ({}))
        throw new Error(data.detail || 'Failed to load scheduled tasks')
      }

      const data = await response.json()
      setTasks(Array.isArray(data) ? data : [])
    } catch (err) {
      setError(err.message || 'Something went wrong while loading scheduled tasks.')
    } finally {
      setIsLoading(false)
    }
  }

  const handleAddTask = async () => {
    if (!newProduct.trim() || !newAddress.trim()) {
      setError('Please enter both product and address')
      return
    }

    setIsAdding(true)
    setError(null)

    try {
      const response = await fetch(`${import.meta.env.VITE_BACKEND_URL}/scheduled-tasks`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          product: newProduct.trim(),
          address: newAddress.trim(),
        }),
      })

      if (!response.ok) {
        const data = await response.json().catch(() => ({}))
        throw new Error(data.detail || 'Failed to add scheduled task')
      }

      // Clear inputs and refresh the list
      setNewProduct('')
      setNewAddress('')
      await fetchScheduledTasks()
    } catch (err) {
      setError(err.message || 'Something went wrong while adding the task.')
    } finally {
      setIsAdding(false)
    }
  }

  const handleDeleteTask = async (id) => {
    setError(null)

    try {
      const response = await fetch(`${import.meta.env.VITE_BACKEND_URL}/scheduled-tasks/${id}`, {
        method: 'DELETE',
      })

      if (!response.ok) {
        const data = await response.json().catch(() => ({}))
        throw new Error(data.detail || 'Failed to delete scheduled task')
      }

      // Refresh the list after successful deletion
      await fetchScheduledTasks()
    } catch (err) {
      setError(err.message || 'Something went wrong while deleting the task.')
    }
  }

  return (
    <div className="scheduled-container">
      <div className="scheduled-header">
        <h2>⏰ Scheduled Scrapes</h2>
        <p>Review the products and addresses that are queued for scraping</p>
      </div>

      {isLoading && (
        <div className="scheduled-loading">
          <span className="spinner">⏳</span>
          <span>Loading your scheduled tasks...</span>
        </div>
      )}

      {!isLoading && error && (
        <div className="status-message error">
          <span className="status-icon">❌</span>
          {error}
        </div>
      )}

      {!isLoading && !error && (
        <>
          {tasks.length === 0 ? (
            <div className="scheduled-empty">
              <div className="empty-icon">📭</div>
              <h3>No scheduled scrapes yet</h3>
              <p>
                Use the <strong>Upload</strong> or <strong>Enter Manually</strong> tabs to create new scraping jobs.
              </p>
            </div>
          ) : (
            <div className="scheduled-list-card">
              <div className="scheduled-list-header">
                <div className="header-main">
                  <h3>📝 Scheduled Tasks</h3>
                  <span className="badge">{tasks.length} item{tasks.length !== 1 ? 's' : ''}</span>
                </div>
                <p className="header-subtitle">
                  These entries were created from your previous uploads and manual submissions.
                </p>
              </div>

              <div className="scheduled-table">
                <div className="scheduled-table-head">
                  <div className="col-product">Product</div>
                  <div className="col-address">Address</div>
                  <div className="col-created">Created</div>
                  <div className="col-action">Action</div>
                </div>

                <div className="scheduled-table-body">
                  {tasks.map((task, index) => (
                    <div key={task.id || index} className="scheduled-row">
                      <div className="col-product">
                        <span className="row-label-mobile">Product</span>
                        <span className="product-text">{task.product || '—'}</span>
                      </div>
                      <div className="col-address">
                        <span className="row-label-mobile">Address</span>
                        <span className="address-text">{task.address || '—'}</span>
                      </div>
                      <div className="col-created">
                        <span className="row-label-mobile">Created</span>
                        <span className="created-text">{formatDate(task.created_at)}</span>
                      </div>
                      <div className="col-action">
                        <span className="row-label-mobile">Action</span>
                        <button
                          className="delete-button"
                          onClick={() => handleDeleteTask(task.id)}
                          title="Delete this task"
                        >
                          🗑️ Delete
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}

          {/* Add new task row - always visible */}
          <div className="scheduled-list-card">
            <div className="scheduled-table">
              {tasks.length > 0 && (
                <div className="scheduled-table-head">
                  <div className="col-product">Product</div>
                  <div className="col-address">Address</div>
                  <div className="col-created">Action</div>
                </div>
              )}
              <div className="scheduled-table-body">
                <div className="scheduled-row scheduled-row-add">
                  <div className="col-product">
                    <span className="row-label-mobile">Product</span>
                    <input
                      type="text"
                      className="add-input"
                      placeholder="Enter product"
                      value={newProduct}
                      onChange={(e) => setNewProduct(e.target.value)}
                      onKeyPress={(e) => {
                        if (e.key === 'Enter' && !isAdding) {
                          handleAddTask()
                        }
                      }}
                      disabled={isAdding}
                    />
                  </div>
                  <div className="col-address">
                    <span className="row-label-mobile">Address</span>
                    <input
                      type="text"
                      className="add-input"
                      placeholder="Enter address"
                      value={newAddress}
                      onChange={(e) => setNewAddress(e.target.value)}
                      onKeyPress={(e) => {
                        if (e.key === 'Enter' && !isAdding) {
                          handleAddTask()
                        }
                      }}
                      disabled={isAdding}
                    />
                  </div>
                  <div className="col-created">
                    <button
                      className="add-button"
                      onClick={handleAddTask}
                      disabled={isAdding || !newProduct.trim() || !newAddress.trim()}
                    >
                      {isAdding ? 'Adding...' : 'Add'}
                    </button>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  )
}
