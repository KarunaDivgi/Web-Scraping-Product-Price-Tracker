import requests
from bs4 import BeautifulSoup
import smtplib
from email.mime.text import MIMEText

# Get the product price from Amazon
def get_price(url):
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36'
        }
        response = requests.get(url, headers=headers)
        soup = BeautifulSoup(response.content, 'html.parser')

        # Find price using class
        price_block = soup.find("span", class_="a-price-whole")
        if price_block:
            price = price_block.text.strip().replace(',', '').replace('.', '')
            return float(price)
        else:
            print("[ERROR] Price not found.")
            return None

    except Exception as e:
        print(f"[ERROR] Exception while fetching price: {e}")
        return None

# Send email alert
def send_email(subject, body, to_email, from_email, from_password):
    try:
        msg = MIMEText(body)
        msg['Subject'] = subject
        msg['From'] = from_email
        msg['To'] = to_email

        server = smtplib.SMTP_SSL('smtp.gmail.com', 465)
        server.login(from_email, from_password)
        server.send_message(msg)
        server.quit()
        print("[SUCCESS] Email sent successfully!")
    except Exception as e:
        print(f"[ERROR] Failed to send email: {e}")

# Main
if __name__ == "__main__":
    url = "https://www.amazon.in/HP-i3-1315U-Anti-Glare-Micro-Edge-15-6-inch/dp/B0C3RF3HT3/"
    target_price = 37000

    from_email = ""  # use your gmail
    from_password = ""  # Use App Password for Gmail
    to_email = ""    #use another gmail

    print("🔍 Checking current price...")
    current_price = get_price(url)

    if current_price is not None:
        print(f"💰 Current price: ₹{current_price}")
        if current_price <= target_price:
            subject = "🎉 Amazon Price Drop Alert!"
            body = f"The product price dropped to ₹{current_price}!\nCheck it here: {url}"
            send_email(subject, body, to_email, from_email, from_password)
        else:
            print("📈 No drop — current price is higher than your target.")
    else:
        print("⚠️ Failed to fetch the current price.")
