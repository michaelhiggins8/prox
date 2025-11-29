import React, { useState } from 'react'
import Upload from './Upload'
import Enter from './Enter'
import Scheduled from './Scheduled'
import './Scraper.css'

export default function Scraper() {
  const [activeMode, setActiveMode] = useState('upload')

  return (
    <div className="scraper-container">
      <div className="scraper-content">
        {/* Sidebar Navigation */}
        <div className="scraper-sidebar">
          <div className="sidebar-title">
            <span className="sidebar-icon">📋</span>
            Input Method
          </div>
          
          <div className="sidebar-options">
            <button 
              className={`sidebar-option ${activeMode === 'upload' ? 'active' : ''}`}
              onClick={() => setActiveMode('upload')}
            >
              <span className="option-icon">📁</span>
              <div className="option-content">
                <div className="option-title">Upload File</div>
                <div className="option-description">Upload CSV or Excel file</div>
              </div>
            </button>

            <button 
              className={`sidebar-option ${activeMode === 'enter' ? 'active' : ''}`}
              onClick={() => setActiveMode('enter')}
            >
              <span className="option-icon">✏️</span>
              <div className="option-content">
                <div className="option-title">Enter Manually</div>
                <div className="option-description">Type products and addresses</div>
              </div>
            </button>

            <button 
              className={`sidebar-option ${activeMode === 'scheduled' ? 'active' : ''}`}
              onClick={() => setActiveMode('scheduled')}
            >
              <span className="option-icon">⏰</span>
              <div className="option-content">
                <div className="option-title">Scheduled</div>
                <div className="option-description">View scheduled scrapes</div>
              </div>
            </button>
          </div>

          <div className="sidebar-footer">
            <div className="step-indicator">
              Prox
            </div>
            <div className="progress-bar">
              <div className="progress-fill" style={{width: '100%'}}></div>
            </div>
          </div>
        </div>

        {/* Main Content Area */}
        <div className="scraper-main">
          {activeMode === 'upload' && <Upload />}
          {activeMode === 'enter' && <Enter />}
          {activeMode === 'scheduled' && <Scheduled />}
        </div>
      </div>
    </div>
  )
}
