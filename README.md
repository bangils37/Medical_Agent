# Medical-Workflow-Service Backend

## Customization Features

### Logging Configuration

The application provides comprehensive logging with the following environment variables:

```bash
# Log level: DEBUG, INFO, WARNING, ERROR, CRITICAL
LOG_LEVEL=INFO

# Maximum size per log file in MB before rotation (default: 100MB)
LOG_MAX_MB_PER_DAY=100

# Maximum number of backup files to keep per day (default: 10)
LOG_MAX_FILES_PER_DAY=10

# Number of days to keep log files (default: 90 days = 3 months, 0 = keep forever)
LOG_RETENTION_DAYS=90

# Enable PII redaction in logs (default: false)
LOG_REDACT_PII=false

# Enable debug for all loggers including uvicorn, fastapi (default: false)
DEBUG_ALL_LOGGERS=false
```

#### Log File Management

- **Daily Rotation**: New log file created each day with format `YYYY-MM-DD.log`
- **Size-based Rotation**: When a log file exceeds the size limit, it's rotated to `YYYY-MM-DD.1.log`, `YYYY-MM-DD.2.log`, etc.
- **Automatic Cleanup**: Old log files beyond the retention period are automatically deleted
- **Timezone**: All timestamps use GMT+7 (Hanoi timezone)

### Data Storage Configuration

The application stores all data files in the `data/` directory and logs in the `logs/` directory at the project root level:

```
Jini_AI_Agent_Backend/
├── backend/          # Application code
├── data/            # All data files
│   ├── chat_history.json
│   ├── conversations.db
│   ├── events_data.json
│   ├── family_data.json
│   ├── notes_data.json
│   ├── sessions_data.json
│   └── temp_files/
├── frontend/        # Frontend code
└── logs/           # Log files
    ├── 2025-07-30.log
    ├── 2025-07-30.1.log
    └── 2025-07-29.log
```

You can customize the directories by setting environment variables:

```bash
# Custom data directory (default: project_root/data)
DATA_DIR=/path/to/your/data/directory

# Custom logs directory (default: project_root/logs)
LOGS_DIR=/path/to/your/logs/directory
```

### Port Customization

You can customize the ports used by the backend and frontend services by setting environment variables before running docker-compose:

```bash
# Customize backend port (default: 8000)
export BACKEND_PORT=8080

# Customize frontend port (default: 9000)
export FRONTEND_PORT=9090

# Start the services with custom ports
docker-compose up
```

### Basic Authentication

The backend API is protected with basic authentication for all endpoints except:
- GET requests
- Root endpoint (/)
- Health check endpoint (/health)

You can customize the basic authentication credentials by setting environment variables:

```bash
# Customize basic auth username (default: admin)
export BASIC_AUTH_USERNAME=your_username

# Customize basic auth password (default: password)
export BASIC_AUTH_PASSWORD=your_secure_password

# Start the services with custom authentication
docker-compose up
```

Alternatively, you can modify these values in the `.env` file.

## Using the API with Basic Authentication

When making requests to protected endpoints, you need to include the basic authentication header:

```bash
# Example using curl
curl -X POST http://localhost:8000/chat \
  -H "Authorization: Basic $(echo -n 'username:password' | base64)" \
  -H "Content-Type: application/json" \
  -d '{"session_id": "123", "messages": [{"role": "user", "content": {"type": "text", "text": "Hello"}}]}'
```

In JavaScript/fetch:

```javascript
const username = 'username';
const password = 'password';
const base64Credentials = btoa(`${username}:${password}`);

fetch('http://localhost:8000/chat', {
  method: 'POST',
  headers: {
    'Authorization': `Basic ${base64Credentials}`,
    'Content-Type': 'application/json'
  },
  body: JSON.stringify({
    session_id: '123',
    messages: [{ role: 'user', content: { type: 'text', text: 'Hello' }}]
  })
})
.then(response => response.json())
.then(data => console.log(data));
```