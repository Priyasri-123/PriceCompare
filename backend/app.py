import mysql.connector
from flask import Flask, request, jsonify
from flask_cors import CORS
from scraper import get_amazon_price, get_nykaa_price,get_myntra_price,get_meesho_price,get_shopsy_price
from werkzeug.security import generate_password_hash, check_password_hash
import concurrent.futures
import time

app = Flask(__name__)
CORS(app)

# Database Configuration
db_config = {
    'host': 'localhost',
    'user': 'root',      # Default XAMPP/MySQL user
    'password': 'Priya123',      # Default is empty; add yours if you set one
    'database': 'project'
}

def get_db_connection():
    return mysql.connector.connect(**db_config)


def staggered_scraper(func, query, delay):
    time.sleep(delay) # Wait a bit before starting this specific scraper
    return func(query)

@app.route('/compare', methods=['POST'])
def compare():
    query = request.json.get('query').lower()
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # 1. CHECK CACHE FIRST
    cursor.execute("SELECT platform, product_name as name, price, discount_info, link FROM product_cache WHERE query_name = %s", (query,))
    cached_results = cursor.fetchall()

    if cached_results:
        print("Data found in Database! Serving instantly...")
        cursor.close()
        conn.close()
        return jsonify(cached_results)

    # 2. IF NOT IN CACHE, SCRAPE IN PARALLEL (Fast Step)
    print("Not in database. Scraping all platforms at once...")
    
    # Define your scraper functions in a list
    scrapers = [get_amazon_price,  get_myntra_price, get_meesho_price, get_shopsy_price]
    #get_flipkart_price,
    
    # In app.py
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
    # This ensures only 2 browsers are open at any given time
        futures = [executor.submit(staggered_scraper, s, query, i * 5) for i, s in enumerate(scrapers)]
        results = [f.result() for f in concurrent.futures.as_completed(futures)]
    

    # 3. SAVE TO DATABASE FOR NEXT TIME
    for res in results:
        # Check if price is a valid number and not N/A
        if res.get('price') and res['price'] != "N/A": 
            try:
                cursor.execute("""
                    INSERT INTO product_cache (query_name, platform, product_name, price, discount_info, link)
                    VALUES (%s, %s, %s, %s, %s, %s)
                """, (query, res['platform'], res['name'], res['price'], res.get('discount_info', ''), res['link']))
            except Exception as e:
                print(f"Error saving to DB: {e}")
    
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify(results)

@app.route('/history/<product_name>', methods=['GET'])
def get_history(product_name):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    # Fetch all previous records for this product to show the trend
    query = "SELECT price, updated_at FROM product_cache WHERE query_name = %s ORDER BY updated_at ASC"
    cursor.execute(query, (product_name.lower(),))
    history = cursor.fetchall()
    
    cursor.close()
    conn.close()
    return jsonify(history)

@app.route('/register', methods=['POST'])
def register():
    data = request.json
    hashed_password = generate_password_hash(data['password'])
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO users (username, email, password) VALUES (%s, %s, %s)", 
                       (data['username'], data['email'], hashed_password))
        conn.commit()
        return jsonify({"message": "User registered successfully!"}), 201
    except:
        return jsonify({"error": "User already exists!"}), 400
    finally:
        cursor.close()
        conn.close()

@app.route('/login', methods=['POST'])
def login():
    data = request.json
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM users WHERE email = %s", (data['email'],))
    user = cursor.fetchone()
    
    if user and check_password_hash(user['password'], data['password']):
        return jsonify({"message": "Login successful!", "username": user['username']})
    else:
        return jsonify({"error": "Invalid credentials!"}), 401

if __name__ == '__main__':
    app.run(debug=True, port=5000)