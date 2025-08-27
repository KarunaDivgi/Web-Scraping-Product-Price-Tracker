from flask import Flask, request, render_template              #create the web application, Renders HTML templates from templates folder.
import pandas as pd
import requests
from bs4 import BeautifulSoup
from datetime import datetime, timedelta
from sklearn.ensemble import RandomForestRegressor
import smtplib
from email.mime.text import MIMEText
import os

app = Flask(__name__, template_folder=os.path.join(os.path.dirname(os.path.dirname(__file__)), 'templates'))


CSV_FILE = "price_data.csv"

# ----------------- Helper Functions -----------------
def format_url(raw_url):
    if not raw_url.startswith("http"):
        return "https://" + raw_url.strip()
    return raw_url

 # Fetch Price from Amazon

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
            return None
    except:
        return None

#Save Price to CSV

def save_price(url):
    price = get_price(url)
    if price:
        today = datetime.now().strftime('%Y-%m-%d')
        df = pd.DataFrame([[today, price]], columns=['Date', 'Price'])
        try:
            old = pd.read_csv(CSV_FILE)
            df = pd.concat([old, df])
        except FileNotFoundError:
            pass
        df.drop_duplicates(subset='Date').to_csv(CSV_FILE, index=False)
        return price
    return None

#Train the Model

def train_model(future_date_str):
    df = pd.read_csv(CSV_FILE)
    df['Date'] = pd.to_datetime(df['Date'])
    df['Days'] = (df['Date'] - df['Date'].min()).dt.days

    X = df[['Days']].values
    y = df['Price'].values

    model = RandomForestRegressor(n_estimators=100, random_state=42)
    model.fit(X, y)

    future_date = pd.to_datetime(future_date_str)
    future_days = (future_date - df['Date'].min()).days
    predicted_price = model.predict([[future_days]])[0]
    return predicted_price

#Send Email Alert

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
        return True
    except:
        return False

# ----------------- Flask Routes -----------------
@app.route('/')
def home():
    return render_template("index.html")

@app.route('/predict', methods=['POST'])
def predict():
    url = format_url(request.form['url'])
    future_date = request.form['date']
    email_alert = request.form.get('email_alert', 'off') == 'on'

    # Optional: Fill your email credentials here
    from_email = "karunard26@gmail.com"
    from_password = "tppy usvw rykf cjxq"
    to_email = "karunadivgi@gmail.com"

    today_price = save_price(url)
    if today_price is None:
        return render_template("index.html", message="Error: Unable to fetch price. Check URL.")

    predicted_price = train_model(future_date)

    if predicted_price < today_price:
        trend = "decreased 📉"
        alert = True
    elif predicted_price > today_price:
        trend = "increased 📈"
        alert = False
    else:
        trend = "stay the same ➡️"
        alert = False

    email_status = None
    if email_alert and alert:
        subject = "📉 Price Drop Alert (ML Prediction)"
        body = (f"Today's Price: ₹{today_price:.2f}\n"
                f"Predicted Price on {future_date}: ₹{predicted_price:.2f}\n"
                f"The price is expected to {trend}.\n\n"
                f"Product link: {url}")
        if send_email(subject, body, to_email, from_email, from_password):
            email_status = "Email alert sent!"
        else:
            email_status = "Failed to send email."

    return render_template(
        "index.html",
        today_price=f"{today_price:.2f}",
        predicted_price=f"{predicted_price:.2f}",
        trend=trend,
        email_status=email_status
    )

if __name__ == "__main__":
    app.run(debug=True)
