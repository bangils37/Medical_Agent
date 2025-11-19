# Database Schema

## Tables

### `chat_sessions`
- `id`: UUID (Primary Key)
- `user_id`: UUID
- `title`: String
- `created_at`: Timestamp
- `updated_at`: Timestamp

### `messages`
- `id`: UUID (Primary Key)
- `session_id`: UUID (Foreign Key)
- `role`: Enum ('user', 'assistant')
- `content`: Text
- `metadata`: JSON (Intent, Urgency, etc.)
- `created_at`: Timestamp

> [!IMPORTANT]
> Fixed issue where `updated_at` was not being refreshed on new message insertion.
