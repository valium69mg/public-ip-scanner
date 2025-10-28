# Public IP Scanner with Docker Compose

This project monitors your public IP address, stores changes in a MySQL database, and sends notifications via Telegram.

## Features

- Tracks public IP changes using [ipify API](https://api.ipify.org)
- Stores IP history in MySQL
- Sends Telegram alerts when IP changes
- Configurable scan interval and backoff
- Runs in Docker using `docker-compose`

## Requirements

- Docker & Docker Compose installed
- Telegram bot token and chat ID

## Project Structure

```
project/
├── myenv/
├── src/
│   ├── main.py
├── .env
├── .gitignore
├── docker-compose.yml
├── Dockerfile
├── README.md
├── requirements.txt
```

## Environment Variables

Create a `.env` file in the project root:

```
DB_HOST=mysql
DB_USER=root
DB_PASSWORD=yourpassword
DB_NAME=public-ip-scanner
BOT_TOKEN=your-telegram-bot-token
BOT_CHAT_ID=your-chat-id
INTERVAL=3600
BACKOFF_INCREMENT=60
MYSQL_ROOT_PASSWORD=yourpassword
MYSQL_DATABASE=public-ip-scanner
```

## Build and Run

1. Clone the repository:

```
git clone https://github.com/valium69mg/public-ip-scanner.git
cd public-ip-scanner
```

2. Create `.env` file as shown above.

3. Build and start containers:

```
docker compose up -d --build
```

4. Check logs:

```
docker logs -f app
```

## Stopping the Services

```
docker compose down
```

## Notes

- Ensure MySQL container is healthy before app starts.
- Use `docker compose down -v` to remove volumes if needed.
