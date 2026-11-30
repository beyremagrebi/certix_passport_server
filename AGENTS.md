# Certix Passport — Project Specification for AI Agents

## Project Overview

**Certix Passport** is a microservices-based backend system for managing digital passports/credentials. The system is built with Python (Flask) services, PostgreSQL database, and NGINX gateway, orchestrated via Docker Compose.

**Repository**: `certix_passport_server`
**Primary Language**: Python 3.11+
**Framework**: Flask with SQLAlchemy (async)
**Package Manager**: Poetry
**Database**: PostgreSQL 15+
**Gateway**: NGINX
**Containerization**: Docker & Docker Compose

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
                        NGINX Gateway (Port 80/443)
└─────────────────────────────────────────────────────────────────┘
                                    │
        ┌───────────────────────────┼───────────────────────────┐
        ▼                           ▼                           ▼
┌───────────────┐           ┌───────────────┐           ┌───────────────┐
│ User Service  │           │Passport Service│          │ Event Service │
│   (Port 8001) │           │  (Port 8002)  │           │  (Port 8003)  │
└───────┬───────┘           └───────┬───────┘           └───────┬───────┘
        │                           │                           │
        └───────────────────────────┼───────────────────────────┘
                                    ▼
                         ┌─────────────────────┐
                         │  PostgreSQL Database │
                         │      (Port 5432)     │
                         └─────────────────────┘
```

### Service Boundaries

| Service | Responsibility | Port | Status |
|---------|---------------|------|--------|
| **User Service** | Authentication, authorization, user profiles, profile photos, email confirmation, password reset | 8001 | ✅ Implemented |
| **Passport Service** | Digital passport/credential management | 8002 | 🚧 Planned (`.gitkeep` only) |
| **Event Service** | Event sourcing, audit logs, notifications | 8003 | 🚧 Planned (`.gitkeep` only) |
| **Achievement Service** | Badges, achievements, gamification | - | 🚧 Planned (`.gitkeep` only) |

---

## Technical Stack Details

### User Service (Implemented)

#### Core Dependencies (`pyproject.toml`)
```toml
[tool.poetry.dependencies]
python = "^3.11"
flask = "^3.0"
flask-sqlalchemy = "^3.1"
flask-migrate = "^4.0"
psycopg2-binary = "^2.9"
python-jose = "^3.3"          # JWT handling
passlib = "^1.7"              # Password hashing (bcrypt)
pydantic = "^2.5"             # Validation & serialization
pydantic-settings = "^2.1"    # Settings management
python-dotenv = "^1.0"
email-validator = "^2.1"
pillow = "^10.1"              # Image processing
brevo-python = "^2.0"         # Email provider (optional)
```

#### Project Structure
```
services/user-service/
├── src/app/
│   ├── __init__.py              # Flask app factory
│   ├── cli.py                   # CLI commands (Flask CLI)
│   ├── config.py                # Configuration (Pydantic Settings)
│   ├── database.py              # SQLAlchemy setup
│   ├── extensions.py            # Flask extensions init
│   ├── models/                  # SQLAlchemy models
│   │   ├── base.py              # Base model, UUID mixin, timestamps
│   │   ├── user.py              # User model
│   │   ├── user_role.py         # UserRole enum (ADMIN, MEMBER)
│   │   ├── refresh_token.py     # Refresh token model
│   │   ├── email_confirmation_token.py
│   │   └── password_reset_token.py
│   ├── schemas/                 # Pydantic schemas (request/response)
│   │   ├── user.py
│   │   └── member.py
│   ├── repositories/            # Data access layer
│   │   ├── user_repository.py
│   │   └── refresh_token_repository.py
│   ├── services/                # Business logic
│   │   ├── auth.py              # Authentication service
│   │   ├── user.py              # User management
│   │   ├── profile_photo.py     # Profile photo handling
│   │   ├── email.py             # Email abstraction
│   │   ├── email_confirmation.py
│   │   ├── password_reset.py
│   │   └── admin_user.py        # Admin operations
│   ├── validators/              # Input validation (Pydantic)
│   │   ├── auth.py
│   │   ├── user.py
│   │   ├── profile.py
│   │   ├── profile_photo.py
│   │   └── admin_user.py
│   ├── controllers/             # Request handling
│   │   ├── auth.py
│   │   ├── user.py
│   │   ├── profile.py
│   │   └── email_confirmation.py
│   ├── routes/                  # Route registration
│   │   ├── __init__.py
│   │   ├── auth.py
│   │   ├── user.py
│   │   ├── profile.py
│   │   ├── admin.py
│   │   └── health.py
│   ├── middlewares/             # Custom middleware
│   │   └── jwt_middleware.py    # JWT validation middleware
│   ├── decorators/              # Auth decorators
│   │   └── authorization.py     # @require_role, @require_auth
│   ├── handlers/                # Error handlers
│   │   └── error_handlers.py
│   ├── utils/                   # Utilities
│   │   ├── api_response.py      # Standardized API responses
│   │   ├── slug.py              # Slug generation
│   │   └── search.py            # Search utilities
│   └── storage/                 # File storage abstraction
│       └── profile_photo.py     # Local filesystem storage
├── migrations/                  # Alembic migrations
│   ├── versions/                # Migration files
│   ├── env.py                   # Alembic environment
│   ├── script.py.mako           # Migration template
│   └── alembic.ini              # Alembic config
├── .env                         # Local environment (gitignored)
├── .env.example                 # Example environment
├── poetry.lock
└── pyproject.toml
```

---

## Database Schema (User Service)

### Tables

#### `users`
| Column | Type | Constraints |
|--------|------|-------------|
| id | UUID | PK, default=gen_random_uuid() |
| email | VARCHAR(255) | UNIQUE, NOT NULL, INDEX |
| password_hash | VARCHAR(255) | NOT NULL |
| first_name | VARCHAR(100) | NOT NULL |
| last_name | VARCHAR(100) | NOT NULL |
| role | ENUM('ADMIN', 'MEMBER') | NOT NULL, DEFAULT='MEMBER' |
| is_active | BOOLEAN | NOT NULL, DEFAULT=true |
| email_confirmed | BOOLEAN | NOT NULL, DEFAULT=false |
| profile_photo_ref | VARCHAR(500) | NULLABLE |
| public_slug | VARCHAR(100) | UNIQUE, NULLABLE |
| is_public_profile | BOOLEAN | NOT NULL, DEFAULT=false |
| created_at | TIMESTAMP | NOT NULL, DEFAULT=now() |
| updated_at | TIMESTAMP | NOT NULL, DEFAULT=now(), ON UPDATE |

#### `refresh_tokens`
| Column | Type | Constraints |
|--------|------|-------------|
| id | UUID | PK |
| user_id | UUID | FK → users.id, CASCADE DELETE |
| token_hash | VARCHAR(255) | NOT NULL, UNIQUE, INDEX |
| expires_at | TIMESTAMP | NOT NULL |
| created_at | TIMESTAMP | NOT NULL |
| revoked_at | TIMESTAMP | NULLABLE |

#### `email_confirmation_tokens`
| Column | Type | Constraints |
|--------|------|-------------|
| id | UUID | PK |
| user_id | UUID | FK → users.id, CASCADE DELETE |
| token_hash | VARCHAR(255) | NOT NULL, UNIQUE |
| expires_at | TIMESTAMP | NOT NULL |
| created_at | TIMESTAMP | NOT NULL |

#### `password_reset_tokens`
| Column | Type | Constraints |
|--------|------|-------------|
| id | UUID | PK |
| user_id | UUID | FK → users.id, CASCADE DELETE |
| token_hash | VARCHAR(255) | NOT NULL, UNIQUE |
| expires_at | TIMESTAMP | NOT NULL |
| created_at | TIMESTAMP | NOT NULL |
| used_at | TIMESTAMP | NULLABLE |

---

## API Endpoints (User Service)

### Authentication (`/auth`)
| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| POST | `/auth/register` | Register new user | Public |
| POST | `/auth/login` | Login (returns access + refresh tokens) | Public |
| POST | `/auth/refresh` | Refresh access token | Refresh Token |
| POST | `/auth/logout` | Revoke refresh token | Access Token |
| POST | `/auth/forgot-password` | Request password reset email | Public |
| POST | `/auth/reset-password` | Reset password with token | Public |

### Email Confirmation (`/email-confirmation`)
| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| POST | `/email-confirmation/send` | Resend confirmation email | Access Token |
| GET | `/email-confirmation/confirm/<token>` | Confirm email with token | Public |

### User Management (`/users`)
| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| GET | `/users/me` | Get current user profile | Access Token |
| PATCH | `/users/me` | Update current user profile | Access Token |
| DELETE | `/users/me` | Delete own account | Access Token |
| POST | `/users/me/profile-photo` | Upload profile photo | Access Token |
| DELETE | `/users/me/profile-photo` | Delete profile photo | Access Token |

### Profile (`/profile`)
| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| GET | `/profile/<slug>` | Get public profile by slug | Public |

### Admin (`/admin`)
| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| GET | `/admin/users` | List all users (paginated) | Admin |
| GET | `/admin/users/<id>` | Get user by ID | Admin |
| PATCH | `/admin/users/<id>` | Update user (role, status) | Admin |
| DELETE | `/admin/users/<id>` | Delete user | Admin |

### Health (`/health`)
| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| GET | `/health` | Health check | Public |

---

## Configuration (Environment Variables)

### Root `.env` (Project Level)
```env
POSTGRES_DB=certix_dev
POSTGRES_USER=certix
POSTGRES_PASSWORD=your_local_password
```

### User Service `.env` (`services/user-service/.env`)
```env
# Server
PORT=8001

# Database
DATABASE_URL=postgresql+psycopg://certix:your_local_password@127.0.0.1:5432/certix_dev

# Application
SECRET_KEY=replace_with_secure_random_secret

# JWT
JWT_SECRET_KEY=replace_with_secure_random_secret
JWT_ACCESS_TOKEN_EXPIRES_MINUTES=15
JWT_REFRESH_TOKEN_EXPIRES_DAYS=30

# Profile Photo Storage
PROFILE_PHOTO_STORAGE_DIR=./storage/profile-photos
PROFILE_PHOTO_MAX_BYTES=5242880        # 5MB
PROFILE_PHOTO_MAX_WIDTH=2048
PROFILE_PHOTO_MAX_HEIGHT=2048
PROFILE_PHOTO_ALLOWED_FORMATS=JPEG,PNG,WEBP

# Email (Optional - for production)
EMAIL_PROVIDER=console                 # console, brevo, smtp
EMAIL_FROM_ADDRESS=no-reply@example.com
EMAIL_FROM_NAME=Certix Passport

# SMTP (if EMAIL_PROVIDER=smtp)
SMTP_HOST=smtp.example.com
SMTP_PORT=587
SMTP_USERNAME=your-smtp-username
SMTP_PASSWORD=your-smtp-password
SMTP_USE_TLS=true
SMTP_USE_SSL=false

# Brevo (if EMAIL_PROVIDER=brevo)
BREVO_API_KEY=your-brevo-api-key
```

---

## Development Workflow

### Prerequisites
- Git
- Docker Desktop
- Python 3.11+
- Poetry

### Initial Setup
```bash
# 1. Clone
git clone <repo-url>
cd certix_passport_server

# 2. Root .env
cp .env.example .env
# Edit .env with PostgreSQL password

# 3. Start DB & Gateway
docker compose up -d db gateway

# 4. Create database
docker compose run --rm ensure-db

# 5. User Service setup
cd services/user-service
cp .env.example .env
# Edit .env with same DB password + generate SECRET_KEYs

# 6. Install dependencies
poetry install

# 7. Run migrations
poetry run flask --app app db upgrade

# 8. Start service
poetry run user-service
# Runs on http://127.0.0.1:8001
```

### Common Commands
```bash
# Generate new migration
poetry run flask --app app db migrate -m "Description"

# Run tests (when added)
poetry run pytest

# Lint/format (when configured)
poetry run ruff check .
poetry run black .

# Shell access
poetry run flask --app app shell
```

---

## Skills & Knowledge Required

### For AI Agents Working on This Project

#### Core Competencies
| Skill | Level | Description |
|-------|-------|-------------|
| **Python 3.11+** | Expert | Async/await, type hints, dataclasses, modern stdlib |
| **Flask** | Advanced | App factory, blueprints, extensions, CLI, testing |
| **SQLAlchemy 2.0** | Advanced | Async ORM, declarative models, relationships, migrations |
| **Pydantic v2** | Advanced | Settings, validation, serialization, custom validators |
| **PostgreSQL** | Intermediate | UUID, ENUM, indexes, constraints, JSONB |
| **Alembic** | Intermediate | Migration generation, upgrade/downgrade, data migrations |
| **JWT/OAuth2** | Intermediate | Access/refresh tokens, middleware, role-based auth |
| **Docker/Compose** | Intermediate | Multi-service orchestration, networking, volumes |
| **NGINX** | Basic | Reverse proxy, SSL termination, rate limiting |

#### Domain Knowledge
- **Authentication Systems**: Registration, login, password reset, email confirmation, token refresh
- **Authorization**: RBAC (Admin/Member), decorators, middleware
- **File Upload/Storage**: Multipart handling, validation, local storage abstraction
- **Email Systems**: Provider abstraction (console/Brevo/SMTP), templating
- **API Design**: RESTful conventions, standardized responses, error handling
- **Database Design**: Normalization, indexing, soft deletes, audit trails

#### Tools & Practices
- **Poetry**: Dependency management, virtual environments, scripts
- **Git**: Conventional commits, branching strategy
- **Testing**: pytest, fixtures, mocking (when tests added)
- **Code Quality**: Ruff, Black, mypy (when configured)
- **CI/CD**: GitHub Actions (when configured)

---

## Implementation Patterns Used

### 1. Flask App Factory (`src/app/__init__.py`)
```python
def create_app(config=None):
    app = Flask(__name__)
    # Config, extensions, blueprints, error handlers
    return app
```

### 2. Repository Pattern (`src/app/repositories/`)
```python
class UserRepository:
    def __init__(self, session: AsyncSession):
        self.session = session
    
    async def get_by_email(self, email: str) -> User | None:
        ...
```

### 3. Service Layer (`src/app/services/`)
```python
class AuthService:
    def __init__(self, user_repo: UserRepository, token_repo: RefreshTokenRepository):
        self.user_repo = user_repo
        self.token_repo = token_repo
    
    async def login(self, email: str, password: str) -> TokenPair:
        ...
```

### 4. Pydantic Validation (`src/app/validators/`)
```python
class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
```

### 5. Standardized Responses (`src/app/utils/api_response.py`)
```python
def success_response(data=None, message="Success", status_code=200):
    return jsonify({"success": True, "message": message, "data": data}), status_code

def error_response(message="Error", status_code=400, errors=None):
    return jsonify({"success": False, "message": message, "errors": errors}), status_code
```

### 6. JWT Middleware (`src/app/middlewares/jwt_middleware.py`)
- Validates access token on protected routes
- Attaches `current_user` to `g` (Flask global)
- Handles expired/invalid tokens

### 7. Authorization Decorators (`src/app/decorators/authorization.py`)
```python
@require_auth
@require_role(UserRole.ADMIN)
def admin_only_route():
    ...
```

---

## Future Services (Planned)

### Passport Service (`services/passport-service/`)
- Digital passport CRUD
- Credential verification
- Passport templates
- Sharing/revocation
- **Tech**: Same stack as User Service

### Event Service (`services/event-service/`)
- Event sourcing for audit trail
- Domain events publication
- Notification dispatch
- **Tech**: Same stack + possibly Redis/Kafka

### Achievement Service (`services/achievement-service/`)
- Badge/achievement definitions
- User achievement tracking
- Leaderboards
- **Tech**: Same stack

---

## Security Considerations

| Aspect | Implementation |
|--------|---------------|
| **Passwords** | bcrypt via passlib (cost factor 12) |
| **JWT** | RS256 or HS256, short-lived access (15min), long-lived refresh (30 days) |
| **Token Storage** | Refresh tokens hashed in DB, access tokens stateless |
| **Rate Limiting** | NGINX level (to be configured) |
| **CORS** | Configured per environment |
| **Input Validation** | Pydantic on all endpoints |
| **SQL Injection** | SQLAlchemy ORM (parameterized queries) |
| **File Upload** | Format/size/dimension validation, secure filename generation |
| **Secrets** | Environment variables, never committed |

---

## Testing Strategy (To Be Implemented)

### Unit Tests
- Services (business logic)
- Validators
- Utilities
- Repositories (with test DB)

### Integration Tests
- API endpoints (full request/response)
- Authentication flows
- Database migrations

### Tools
- `pytest` + `pytest-asyncio`
- `httpx` for async API testing
- `pytest-postgresql` or testcontainers for DB
- `faker` for test data

---

## Deployment Notes

### Docker Production
```yaml
# docker-compose.prod.yml additions
services:
  user-service:
    build:
      context: ./services/user-service
      dockerfile: Dockerfile.prod
    environment:
      - DATABASE_URL=postgresql+psycopg://user:pass@db:5432/certix_prod
    deploy:
      replicas: 2
      resources:
        limits:
          memory: 512M
```

### Environment-Specific Configs
- **Development**: Local Docker, console email, debug mode
- **Staging**: Cloud DB, Brevo/SMTP email, debug off
- **Production**: Managed DB, SMTP email, secrets management, SSL, monitoring

---

## Useful References

### Key Files to Understand First
1. `services/user-service/src/app/__init__.py` — App factory
2. `services/user-service/src/app/config.py` — All configuration
3. `services/user-service/src/app/models/user.py` — Core user model
4. `services/user-service/src/app/services/auth.py` — Auth logic
5. `services/user-service/src/app/middlewares/jwt_middleware.py` — Auth middleware
6. `services/user-service/src/app/routes/__init__.py` — Route registration
7. `docker-compose.yml` — Service orchestration

### External Documentation
- [Flask Documentation](https://flask.palletsprojects.com/)
- [SQLAlchemy 2.0 Documentation](https://docs.sqlalchemy.org/en/20/)
- [Pydantic v2 Documentation](https://docs.pydantic.dev/)
- [Alembic Documentation](https://alembic.sqlalchemy.org/)
- [Poetry Documentation](https://python-poetry.org/docs/)

---

## Agent Instructions

When working on this project, AI agents should:

1. **Read this file first** to understand the project context
2. **Follow existing patterns** — use repository/service/controller layers
3. **Use Pydantic for validation** — never raw request data
4. **Write migrations** for any schema changes
5. **Add environment variables** to `.env.example` when adding config
6. **Standardize responses** using `api_response.py` utilities
7. **Protect routes** with JWT middleware and auth decorators
8. **Validate file uploads** thoroughly (type, size, dimensions)
9. **Hash secrets** before storing (passwords, tokens)
10. **Keep services decoupled** — communicate via APIs, not shared DB

---

*Generated for AI agent context. Update when project evolves.*