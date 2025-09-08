import datetime
from random import random
from random import uniform

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
import time
import csv


# Set up Selenium WebDriver
def setup_driver():
    # Automatically downloads the correct ChromeDriver
    service = Service(ChromeDriverManager().install())
    options = webdriver.ChromeOptions()
    options.add_argument('--headless')  # Run in headless mode (optional)
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    driver = webdriver.Chrome(service=service, options=options)
    return driver


# Function to scrape data from AliExpress
def scrape_aliexpress_category(driver, url):
    try:
        driver.get(url)
        time.sleep(3)  # Allow time for the page to load

        products = []
        last_height = driver.execute_script("return document.body.scrollHeight")  # Track the page height
        products_count = 0
        # while True:
        # Scroll to the bottom of the page
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        # time.sleep(5)  # Wait for more products to load

        product_cards = driver.find_elements(By.CSS_SELECTOR, "div._2FypS")
        for card in product_cards[len(products):]:
            try:
                # Extract product name
                product_name = card.find_element(By.CSS_SELECTOR, "div.G7dOC").text

                # Extract product price
                price = card.find_element(By.CSS_SELECTOR, "._1zEQq, .U-S0j").text

                # Extract sales volume (if available)
                try:
                    sales_volume = card.find_element(By.CSS_SELECTOR, "span.Ktbl2").text
                except:
                    sales_volume = "No sales data"
                # Extract Extra discount
                try:
                    extra_discount = card.find_element(By.CSS_SELECTOR, "span._1BSEX._3dc7w").text
                except:
                    extra_discount = "No extra discount"

                # Extract product rating (if available)
                try:
                    rating = card.find_element(By.CSS_SELECTOR, "._3TqP9 .t9_CA .Ktfxu").text
                except:
                    rating = "No rating"

                # Append extracted data to the products list
                products.append({
                    "name": product_name,
                    "price": price,
                    "sales_volume": sales_volume,
                    "extra_discount": extra_discount,
                    "rating": rating,
                    "load_timestamp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                })
            except Exception as e:
                print(f"Error extracting product: {e}")

            # Break if no new products are loaded
            # if len(products) == products_count:
            #     print("No new products loaded. Scrolling complete.")
            #     break
            # products_count = len(products)
            #
            # # Check if the page height has stopped increasing
            # new_height = driver.execute_script("return document.body.scrollHeight")
            # if new_height == last_height:
            #     print("Scrolled to bottom, no more products to load.")
            #     break
            # last_height = new_height

        return products

    finally:
        driver.quit()  # Quit the driver once scraping is done


# Save extracted data to a CSV file
def save_to_csv(products, page_num):
    filename = f"aliexpress_products_page_{page_num}.csv"
    with open(filename, "a", newline="", encoding="utf-8") as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=["name", "price", "sales_volume", "extra_discount", "rating", "load_timestamp"])
        writer.writeheader()
        writer.writerows(products)

    print(f"Data saved to {filename}")


# Main function
def main():
    # URL of the Toys category on AliExpress
    url1 = "https://www.aliexpress.com/p/calp-plus/index.html?spm=a2g0o.home.allcategoriespc.14.650c76dbMLu5mG&categoryTab=toys_%2526_games"

    # Set up the Selenium driver
    driver = setup_driver()

    # Scrape data (e.g., first 3 pages)
    for page in range(1, 11): # full report 61
        if page == 1:
            products = scrape_aliexpress_category(driver, url1)
        else:
            products = scrape_aliexpress_category(driver, f"{url1}&page={page}")
        time.sleep(uniform(3,6))
        # Save data to CSV
        if products:
            save_to_csv(products, page)
        else:
            print("No products were scraped.")
            break


if __name__ == "__main__":
    main()
