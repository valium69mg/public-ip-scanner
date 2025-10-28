import os
import pymysql
from dotenv import load_dotenv
import time
import logging
import requests
from datetime import datetime

# Load environment variables
load_dotenv()

host = os.getenv("DB_HOST")
user = os.getenv("DB_USER")
password = os.getenv("DB_PASSWORD")
database = os.getenv("DB_NAME")
bot_chat_id = os.getenv("BOT_CHAT_ID")
bot_token = os.getenv("BOT_TOKEN")

# WAIT FOR DB INITIALIZATION
time.sleep(15)

# LOGGING
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)

# API
API_URL = "https://api.ipify.org?format=json"

def get_connection():
    return pymysql.connect(
        host=host,
        user=user,
        password=password,
        database=database,
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor
    )

def init_db():
    conexion = get_connection()
    try:
        with conexion.cursor() as cursor:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS scans (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    ip VARCHAR(45) NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS daily_reports (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    report_date DATE NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
        conexion.commit()
    finally:
        conexion.close()

def get_last_ip():
    conexion = get_connection()
    try:
        with conexion.cursor() as cursor:
            cursor.execute("SELECT ip FROM scans ORDER BY id DESC LIMIT 1;")
            result = cursor.fetchone()
            return result["ip"] if result and result["ip"] is not None else None
    except Exception as e:
        logging.error(f"Error fetching last IP: {e}")
        return None
    finally:
        conexion.close()

def insert_ip(ip):
    conexion = get_connection()
    try:
        with conexion.cursor() as cursor:
            cursor.execute("INSERT INTO scans (ip) VALUES (%s);", (ip,))
        conexion.commit()
    except Exception as e:
        logging.error(f"Error inserting IP: {e}")
    finally:
        conexion.close()

def get_public_ip():
    try:
        response = requests.get(API_URL, timeout=5)
        return response.json().get("ip")
    except Exception as e:
        logging.warning(f"Could not retrieve public IP: {e}")
        return None

def monitor_ip(interval=3600):
    backoff = 0
    while True:
        last_ip = get_last_ip()
        now = datetime.now()
        last_report_date = get_last_report_date()

        if last_report_date != now.date() and last_ip:
            logging.info(f"Daily report: Last IP = {last_ip}")
            send_telegram(f"Daily IP update: {last_ip}")
            insert_report_date(now.date())

        current_ip = get_public_ip()
        insert_ip(current_ip)

        if current_ip:
            logging.info(f"Current IP: {current_ip}")
            if last_ip != current_ip:
                logging.info(f"IP changed: {last_ip} -> {current_ip}")
                send_telegram(f"IP changed: {last_ip} -> {current_ip}")
            backoff = 0
        else:
            backoff += int(os.getenv('BACKOFF_INCREMENT'))
            interval += backoff
            logging.warning(f"API failed, increasing interval to {interval}s")

        time.sleep(interval)
        
import math

def send_telegram(message, max_retries=5, base_delay=2):
    if not bot_chat_id or not bot_token:
        raise ValueError("BOT_CHAT_ID or BOT_TOKEN is missing in environment variables.")
    
    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    data = {
        "chat_id": bot_chat_id,
        "text": message
    }

    for attempt in range(max_retries):
        try:
            response = requests.post(url, data=data, timeout=10)
            if response.status_code == 200:
                logging.info("Message sent successfully!")
                return True
            else:
                logging.warning(f"Failed to send message: {response.text}")
        except Exception as e:
            logging.warning(f"Error sending Telegram message: {e}")

        delay = base_delay * (2 ** attempt)
        logging.info(f"Retrying in {delay}s (attempt {attempt + 1}/{max_retries})...")
        time.sleep(delay)

    logging.error("All retry attempts failed.")
    return False
        
def get_last_report_date():
    conexion = get_connection()
    try:
        with conexion.cursor() as cursor:
            cursor.execute("SELECT report_date FROM daily_reports ORDER BY id DESC LIMIT 1;")
            result = cursor.fetchone()
            return result["report_date"] if result else None
    finally:
        conexion.close()

def insert_report_date(report_date):
    conexion = get_connection()
    try:
        with conexion.cursor() as cursor:
            cursor.execute("INSERT INTO daily_reports (report_date) VALUES (%s);", (report_date,))
        conexion.commit()
    finally:
        conexion.close()


if __name__ == "__main__":
    logging.info("Starting public ip scanner...")
    init_db()
    monitor_ip(interval=int(os.getenv('INTERVAL')))  