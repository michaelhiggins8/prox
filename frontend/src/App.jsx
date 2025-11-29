import { useState } from 'react'
import reactLogo from './assets/react.svg'
import viteLogo from '/vite.svg'
import './App.css'
import Scraper from './pages/Scraper/Scraper'
import './Navbar.css'

function App() {
  const [count, setCount] = useState(0)

  return (
    <>
      <nav className="navbar">
        <div className="navbar-container">
          <div className="navbar-brand">
            <span className="navbar-icon">🛒</span>
            <span className="navbar-title">Grocery Store Scraper</span>
          </div>
          <div className="navbar-menu">
            {/* 
            <a href="#" className="navbar-link">Home</a>
            <a href="#" className="navbar-link">About</a>
            <a href="#" className="navbar-link">Contact</a>
            */}
          </div>
        </div>
      </nav>
      <Scraper />
    </>
  )
}

export default App
