import React, { useState } from 'react';
import axios from 'axios';
import { Line } from 'react-chartjs-2';
import { Chart as ChartJS, CategoryScale, LinearScale, PointElement, LineElement, Title, Tooltip, Legend } from 'chart.js';

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, Title, Tooltip, Legend);

function App() {
  const [query, setQuery] = useState('');
  const [results, setResults] = useState([]);
  const [loading, setLoading] = useState(false);
  const [historyData, setHistoryData] = useState(null);

  const handleSearch = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      const response = await axios.post('http://127.0.0.1:5000/compare', { query });
      setResults(response.data);
      fetchHistory(query);
    } catch (error) {
      alert("System Error: Ensure Flask and MySQL are running.");
    }
    setLoading(false);
  };

  const fetchHistory = async (product) => {
    try {
      const response = await axios.get(`http://127.0.0.1:5000/history/${product}`);
      const data = response.data;
      
      setHistoryData({
        labels: data.map(entry => new Date(entry.updated_at).toLocaleDateString()),
        datasets: [{
          label: `Price History for ${product} (₹)`,
          data: data.map(entry => entry.price),
          borderColor: '#3498db',
          backgroundColor: 'rgba(52, 152, 219, 0.2)',
          fill: true,
        }]
      });
    } catch (err) {
      console.error("History fetch failed", err);
    }
  };

  const getBestDealIndex = () => {
    const validPrices = results
      .map((item, index) => ({ price: parseFloat(item.price), index }))
      .filter(item => !isNaN(item.price) && item.price > 0);

    if (validPrices.length < 2) return null;
    return validPrices.reduce((min, item) => (item.price < min.price ? item : min), validPrices[0]).index;
  };

  const bestIndex = getBestDealIndex();

  return (
    <div style={{ padding: '40px', fontFamily: 'Arial' }}>
      <h1 style={{textAlign: 'center'}}>Smart Price Comparator & Analyzer</h1>
      
      <form onSubmit={handleSearch} style={{textAlign: 'center', marginBottom: '30px'}}>
        <input 
          type="text" value={query} onChange={(e) => setQuery(e.target.value)}
          placeholder="Search product..." style={{padding: '10px', width: '300px'}}
        />
        <button type="submit" style={{padding: '10px 20px', cursor: 'pointer'}} disabled={loading}>
          {loading ? 'Searching...' : 'Compare Prices'}
        </button>
      </form>

      <div style={{ display: 'flex', justifyContent: 'center', gap: '20px', marginBottom: '50px' }}>
        {results.map((item, index) => (
          <div key={index} style={{ 
            border: index === bestIndex ? '3px solid #27ae60' : '1px solid #ddd', 
            padding: '20px', 
            borderRadius: '10px', 
            width: '300px',
            position: 'relative',
            backgroundColor: index === bestIndex ? '#f0fff4' : '#fff'
          }}>
            {index === bestIndex && (
              <span style={{
                position: 'absolute', top: '-15px', right: '10px', 
                backgroundColor: '#27ae60', color: 'white', 
                padding: '5px 10px', borderRadius: '5px', fontSize: '12px', fontWeight: 'bold'
              }}>
                BEST DEAL
              </span>
            )}
            
            <h3>{item.platform}</h3>
            <p style={{ height: '50px', overflow: 'hidden' }}>{item.name}</p>
            
            {/* CLEANED UP PRICE & DISCOUNT SECTION */}
            <h2 style={{ color: '#27ae60' }}>
              ₹{item.price}
              {item.discount_info && (
                <span style={{ fontSize: '14px', color: 'red', marginLeft: '5px' }}>
                  ({item.discount_info})
                </span>
              )}
            </h2>

            <a href={item.link} target="_blank" rel="noreferrer" style={{
              display: 'inline-block', marginTop: '10px', padding: '8px 15px', 
              backgroundColor: '#3498db', color: 'white', textDecoration: 'none', borderRadius: '5px'
            }}>
              Buy Now
            </a>
          </div>
        ))}
      </div>

      {historyData && (
        <div style={{ width: '80%', margin: '0 auto', padding: '20px', background: '#f9f9f9', borderRadius: '10px' }}>
          <h3>Price Trend Analysis</h3>
          <Line data={historyData} />
        </div>
      )}
    </div>
  );
}

export default App;