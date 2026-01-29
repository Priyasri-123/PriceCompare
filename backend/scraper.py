import time
import re
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


def get_driver():
    options = webdriver.ChromeOptions()
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option('useAutomationExtension', False)
    options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-images")
    options.add_argument("--blink-settings=imagesEnabled=false")
    options.page_load_strategy = 'eager' 
    
    # ONLY ONE DRIVER CALL HERE
    driver = webdriver.Chrome(options=options)
    driver.set_page_load_timeout(60) # Increased from 30
    driver.implicitly_wait(10)
    
    driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
        "source": "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
    })
    driver.set_script_timeout(15)
    return driver

def clean_price_logic(raw_text):
    # Example raw_text: "Rs. 749Rs. 1499(50% OFF)"
    
    # 1. Extract all numbers found in the string
    numbers = re.findall(r'\d+', raw_text.replace(',', ''))
    
    # 2. The first number is usually the current price
    price = numbers[0] if numbers else "0"
    
    # 3. Everything else (like 50% OFF) goes into discount
    discount = ""
    if "(" in raw_text:
        discount = raw_text.split('(')[1].replace(')', '')
    elif "OFF" in raw_text.upper():
        discount = "Discount Applied"
        
    return price, discount


def get_myntra_price(query):
    driver = get_driver()
    try:
        # Myntra search URL structure
        url = f"https://www.myntra.com/{query.replace(' ', '-')}"
        driver.get(url)
        time.sleep(2)

        wait = WebDriverWait(driver, 10)
        # Myntra's price class is often 'product-discountedPrice' or 'product-price'
        price_xpath = "//span[@class='product-discountedPrice'] | //div[@class='product-price']"
        price_element = wait.until(EC.presence_of_element_located((By.XPATH, price_xpath)))
        raw_price_text = price_element.text
        clean_p, clean_d = clean_price_logic(raw_price_text)
        
        return {
            "platform": "Myntra",
            "name": query,
            "price": clean_p,
            "discount_info": clean_d,
            "link": url
        }
    except Exception as e:
        print(f"Myntra Error: {e}")
        return {"platform": "Myntra", "name": "Not found", "price": "N/A", "link": "#"}
    finally:
        driver.quit()

def get_amazon_price(query):
    driver = get_driver()
    try:
        url = f"https://www.amazon.in/s?k={query}"
        driver.get(url)
        
        # INCREASE THIS WAIT: Tell the thread to wait up to 15 seconds for the price
        wait = WebDriverWait(driver, 15)
        price_el = wait.until(EC.presence_of_element_located((By.XPATH, "//span[@class='a-price-whole']")))
        
        raw_text = price_el.text
        name_el = driver.find_element(By.XPATH, "//h2//span")

        # Clean using your logic
        raw_text = price_el.text
        clean_p = re.sub(r'[^\d]', '', raw_text) # Pure numbers for DB
        
        return {
            "platform": "Amazon",
            "name": name_el.text[:50],
            "price": clean_p,
            "discount_info": "", # Amazon often hides discount in a different tag
            "link": url
        }
    except Exception as e:
        print(f"Amazon Error: {e}")
        return {"platform": "Amazon", "name": "Product not found", "price": "N/A", "discount_info": "", "link": "#"}
    finally:
        driver.quit()

def get_meesho_price(query):
    driver = get_driver()
    try:
        # 1. Set a standard window size (helps bypass some bot checks)
        driver.set_window_size(1920, 1080)
        
        url = f"https://www.meesho.com/search?q={query}"
        driver.get(url)
        
        # 2. Longer wait to allow their heavy JavaScript to load
        wait = WebDriverWait(driver, 20)
        
        # 3. Look for ANY element containing a '₹' symbol
        # This is the most "future-proof" way to find a price on Meesho
        price_xpath = "//*[contains(text(), '₹')]"
        price_el = wait.until(EC.presence_of_element_located((By.XPATH, price_xpath)))
        
        # 4. Find product name - Meesho often puts this in a 'p' tag near the price
        # We look for the first 'p' tag that has a class containing 'ProductTitle'
        name_el = driver.find_element(By.CSS_SELECTOR, "p[class*='ProductTitle']")
        
        clean_p, clean_d = clean_price_logic(price_el.text) 
        
        return {
            "platform": "Meesho",
            "name": name_el.text[:50] if name_el else query,
            "price": clean_p,
            "discount_info": clean_d,
            "link": url
        }
    except Exception as e:
        print(f"Meesho still failing: {e}")
        return {"platform": "Meesho", "name": "N/A", "price": "N/A", "link": url}
    finally:
        driver.quit()

def get_shopsy_price(query):
    driver = get_driver()
    try:
        # Shopsy search URL structure
        url = f"https://www.shopsy.in/search?q={query}"
        driver.get(url)
        
        # 1. Wait for the page to render the product grid
        wait = WebDriverWait(driver, 15)
        
        # 2. Shopsy Price Selector (often uses classes like 'Nx9bqj' or 'h_781N')
        # We use a broad XPath to find the first element containing the Rupee symbol
        price_xpath = "//div[contains(text(), '₹')] | //span[contains(text(), '₹')]"
        price_el = wait.until(EC.presence_of_element_located((By.XPATH, price_xpath)))
        
        # 3. Product Name Selector
        # Shopsy usually puts titles in anchors or specific div classes
        name_xpath = "//a[@class='W_B769'] | //div[@class='_2WkVRV'] | //p"
        try:
            name_el = driver.find_element(By.XPATH, name_xpath)
            product_name = name_el.text[:50]
        except:
            product_name = query

        clean_p, clean_d = clean_price_logic(price_el.text) 
        
        return {
            "platform": "Shopsy",
            "name": product_name,
            "price": clean_p,
            "discount_info": clean_d,
            "link": url
        }
    except Exception as e:
        print(f"Shopsy Error: {e}")
        return {"platform": "Shopsy", "name": "Not found", "price": "N/A", "link": url}
    finally:
        driver.quit()


def get_nykaa_price(query):
    driver = get_driver()
    try:
        url = f"https://www.nykaa.com/search/result/?q={query}"
        driver.get(url)
        
        wait = WebDriverWait(driver, 15)
        
        # Nykaa uses a specific class for the current selling price
        price_xpath = "//span[@class='css-1177663'] | //span[contains(text(), '₹')]"
        name_xpath = "//div[@class='css-xrzmfa'] | //div[contains(@class, 'product-title')]"
        
        price_el = wait.until(EC.presence_of_element_located((By.XPATH, price_xpath)))
        name_el = driver.find_element(By.XPATH, name_xpath)
        
        clean_p, clean_d = clean_price_logic(price_el.text) 
        
        return {
            "platform": "Nykaa",
            "name": name_el.text[:50],
            "price": clean_p,
            "discount_info": clean_d,
            "link": url
        }
    except Exception as e:
        print(f"Nykaa Error: {e}")
        return {"platform": "Nykaa", "name": "Not found", "price": "N/A", "link": url}
    finally:
        driver.quit()