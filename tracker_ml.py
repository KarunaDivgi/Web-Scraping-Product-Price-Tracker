import requests
from bs4 import BeautifulSoup
import pandas as pd
from datetime import datetime, timedelta
from sklearn.ensemble import RandomForestRegressor
import smtplib
from email.mime.text import MIMEText
import matplotlib.pyplot as plt
import numpy as np

# Format URL
def format_url(raw_url):
    if not raw_url.startswith("http"):
        return "https://" + raw_url.strip()
    return raw_url

# Get price from Amazon
def get_price(url):
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36'
        }
        response = requests.get(url, headers=headers)
        soup = BeautifulSoup(response.content, 'html.parser')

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

# Save price data daily
def save_price(url, csv_file='price_data.csv'):
    price = get_price(url)
    if price:
        today = datetime.now().strftime('%Y-%m-%d')
        df = pd.DataFrame([[today, price]], columns=['Date', 'Price'])
        try:
            old = pd.read_csv(csv_file)
            df = pd.concat([old, df])
        except FileNotFoundError:
            pass
        df.drop_duplicates(subset='Date').to_csv(csv_file, index=False)
        print(f"[Saved] {today} → ₹{price}")

# Train RandomForest model
def train_model(future_date_str, csv_file='price_data.csv'):
    df = pd.read_csv(csv_file)
    df['Date'] = pd.to_datetime(df['Date'])
    df['Days'] = (df['Date'] - df['Date'].min()).dt.days

    X = df[['Days']].values
    y = df['Price'].values
    model = RandomForestRegressor(n_estimators=100, random_state=42)
    model.fit(X, y)

    # Predict for future date
    future_date = pd.to_datetime(future_date_str)
    future_days = (future_date - df['Date'].min()).days
    predicted_price = model.predict([[future_days]])[0]
    print(f"[Prediction] Price on {future_date.date()}: ₹{predicted_price:.2f}")
    return predicted_price

# Send alert email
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

# Full tracking
def track_price_ml(url, future_date_str, to_email, from_email, from_password, csv_file='price_data.csv'):
    url = format_url(url)
    save_price(url, csv_file)

    today = datetime.now().strftime('%Y-%m-%d')
    predicted_price = train_model(future_date_str, csv_file) 

    try:
        df = pd.read_csv(csv_file)
        df['Date'] = pd.to_datetime(df['Date'])
        today_price_row = df[df['Date'] == pd.to_datetime(today)]
        if not today_price_row.empty:
            today_price = today_price_row.iloc[-1]['Price']
            print(f"[Current] Today's Price ({today}): ₹{today_price:.2f}")
            print(f"[Future] Predicted Price ({future_date_str}): ₹{predicted_price:.2f}")

            if predicted_price < today_price:
                direction = "decreased 📉"
                alert = True
            elif predicted_price > today_price:
                direction = "increased 📈"
                alert = False
            else:
                direction = "stay the same ➡️"
                alert = False

            print(f"[TREND] Price will {direction} by ₹{abs(predicted_price - today_price):.2f}")

            if alert:
                subject = "📉 Price Drop Alert (ML Prediction)"
                body = (f"Today's Price: ₹{today_price:.2f}\n"
                        f"Predicted Price on {future_date_str}: ₹{predicted_price:.2f}\n"
                        f"The price is expected to **{direction}**.\n\n"
                        f"Product link: {url}")
                send_email(subject, body, to_email, from_email, from_password)
            else:
                print("[INFO] No email sent as price is not predicted to drop.")
        else:
            print("[ERROR] Today's price not found in CSV.")
    except Exception as e:
        print(f"[ERROR] While comparing prices: {e}")

# --------------- MAIN ------------------
if __name__ == "__main__":
    url = "https://www.amazon.in/HP-i3-1315U-Anti-Glare-Micro-Edge-15-6-inch/dp/B0C3RF3HT3/"
    future_date_obj = datetime.now() + timedelta(days=2)
    future_date = future_date_obj.strftime('%Y-%m-%d')

    from_email = "karunard26@gmail.com"
    from_password = "tppy usvw rykf cjxq"
    to_email = "karunadivgi@gmail.com"
    print(f"🚀 Starting future price prediction for {future_date}...\n")
    track_price_ml(url, future_date, to_email, from_email, from_password)
    
    
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import requests
from bs4 import BeautifulSoup

# -------- SETTINGS --------
CSV_FILE = 'price_data.csv'
PRODUCT_URL = "https://www.amazon.in/HP-i3-1315U-Anti-Glare-Micro-Edge-15-6-inch/dp/B0C3RF3HT3/"
TARGET_EMAIL = "karunadivgi@example.com"      # 🔁 Change to your email
SENDER_EMAIL = "karunard26@example.com"       # 🔁 Sender email
SENDER_PASSWORD = "tppy usvw rykf cjxq"        # 🔁 Gmail app password
# --------------------------

# 🔎 Step 1: Scrape Current Price from Amazon
headers = {
    "User-Agent": "Mozilla/5.0",
    "Accept-Language": "en-US,en;q=0.5"
}
response = requests.get(PRODUCT_URL, headers=headers)
soup = BeautifulSoup(response.content, 'html.parser')
price_tag = soup.find("span", {"class": "a-price-whole"})

if price_tag:
    current_price = int(float(price_tag.get_text().replace(',', '').strip()))

else:
    print("❌ Could not fetch live price from Amazon.")
    exit()

print(f"\n🟢 Current scraped price: ₹{current_price}")

# 🔁 Step 2: Load & Update Price CSV
today = datetime.today().strftime('%Y-%m-%d')
df = pd.read_csv(CSV_FILE)

if today not in df['Date'].values:
    df = pd.concat([df, pd.DataFrame({'Date': [today], 'Price': [current_price]})], ignore_index=True)
    df.to_csv(CSV_FILE, index=False)

# 🔢 Step 3: Preprocessing & Feature Engineering
df['Date'] = pd.to_datetime(df['Date'])
df = df.sort_values('Date')

df['PrevPrice'] = df['Price'].shift(1)
df.dropna(inplace=True)
df['Trend'] = np.where(df['Price'] < df['PrevPrice'], 1, 0)  # 1 = drop, 0 = no drop

# 🎯 Step 4: Model Training
X = df[['PrevPrice']]
y = df['Trend']
model = RandomForestClassifier(n_estimators=100, random_state=42)
model.fit(X, y)

# 📊 Step 5: Model Evaluation
y_pred = model.predict(X)
print("\n📊 Model Evaluation:")
print("✅ Accuracy: ", round(accuracy_score(y, y_pred), 2))
print("✅ Precision:", round(precision_score(y, y_pred), 2))
print("✅ Recall:   ", round(recall_score(y, y_pred), 2))
print("✅ F1 Score: ", round(f1_score(y, y_pred), 2))

