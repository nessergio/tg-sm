# Quick Start Guide

Get up and running with tg-sm in minutes.

## Prerequisites

- Python 3.12+
- Docker & Docker Compose (optional)
- Redis server (or use Docker Compose)

## Installation

### Quick Install (Docker)

```bash
# 1. Clone the repository
git clone <repository-url>
cd tg-sm

# 2. Create .env file
cat > .env << EOF
REDIS_HOST=redis
REDIS_PORT=6379
REDIS_DB=0
HOST=0.0.0.0
PORT=8000
EOF

# 3. Start everything
docker-compose up -d

# 4. Verify it's running
curl http://localhost:8000/docs
```

### Development Install

```bash
# 1. Clone the repository
git clone <repository-url>
cd tg-sm

# 2. Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# 3. Install dependencies
make install-dev

# 4. Start Redis (in another terminal or use Docker)
docker run -d -p 6379:6379 redis:7-alpine

# 5. Create .env file
cat > .env << EOF
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0
HOST=localhost
PORT=8000
EOF

# 6. Run the application
make run

# Or directly:
python -m tg_sm.main
```

## First API Call

### 1. Create a Bot

```bash
curl -X POST http://localhost:8000/bot/mybot \
  -H 'Content-Type: application/json' \
  -d '{
    "api_id": 12345,
    "api_hash": "your_telegram_api_hash",
    "phone": "1234567890"
  }'
```

Get your Telegram API credentials at: https://my.telegram.org/apps

### 2. Create a Master Session

```bash
# First request - triggers verification code
curl -X POST http://localhost:8000/session/mybot/master

# Response: {"detail": "Waiting for verification code"}
# Check your Telegram app for the code

# Second request - with verification code
curl -X POST http://localhost:8000/session/mybot/master \
  -H 'Content-Type: application/json' \
  -d '{"code": "12345"}'

# Response: {"session": "1AgAOMTQ5Li..."}
```

### 3. Get a Session

```bash
curl http://localhost:8000/session/mybot/master
```

## Common Tasks

### Run Tests

```bash
make test
```

### Format Code

```bash
make format
```

### Run Linters

```bash
make lint
```

### View Logs (Docker)

```bash
docker-compose logs -f app
```

### Stop Services

```bash
docker-compose down
```

### Rebuild Everything

```bash
make docker-rebuild
```

## API Endpoints

All endpoints are documented at: http://localhost:8000/docs

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/bot/{name}` | Create/update bot configuration |
| GET | `/bot/{name}` | Get bot configuration |
| POST | `/session/{bot}/{id}` | Create/authenticate session |
| GET | `/session/{bot}/{id}` | Get session string |
| DELETE | `/session/{bot}/{id}` | Logout from session |
| DELETE | `/kill_slaves/{bot}` | Logout all non-master sessions |

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `REDIS_HOST` | localhost | Redis server host |
| `REDIS_PORT` | 6379 | Redis server port |
| `REDIS_DB` | 0 | Redis database number |
| `HOST` | localhost | API server host |
| `PORT` | 8000 | API server port |

## Troubleshooting

### Connection refused to Redis

```bash
# Check Redis is running
docker-compose ps

# Or if running locally
redis-cli ping
```

### Import errors

```bash
# Reinstall in editable mode
pip install -e .
```

### Port already in use

```bash
# Change port in .env
echo "PORT=8001" >> .env
```

### Tests failing

```bash
# Install dev dependencies
make install-dev

# Clean and retry
make clean
make test
```

## Next Steps

- Read the [README.md](README.md) for detailed documentation
- Check [CHANGELOG.md](CHANGELOG.md) for version history
- Review [LICENSE](LICENSE) for usage terms
- See [MIGRATION_GUIDE.md](MIGRATION_GUIDE.md) if upgrading from v0.0.1

## Getting Help

- Check the [README.md](README.md) Troubleshooting section
- Review API docs at http://localhost:8000/docs
- Check logs: `docker-compose logs -f`

## Project Structure

```
tg-sm/
├── src/tg_sm/         # Source code
├── tests/             # Test suite
├── Makefile          # Common commands
├── docker-compose.yml # Docker setup
└── .env              # Configuration
```

That's it! You're ready to manage Telegram sessions. 🚀
