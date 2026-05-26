# Sistema de Reservas de Restaurante

Backend FastAPI + frontend SvelteKit para gestionar reservas de un restaurante.

> **Nota:** La CLI original fue retirada. El archivo `~/.reservas-restaurante/reservas.json` ya no se usa.
>
> **Nota:** Las carpetas `version-pseint/` y `version-python-cli/` son versiones legadas de referencia y no forman parte del sistema ejecutable actual.

## Requisitos

- Python ≥ 3.10
- Node.js ≥ 20 (CI usa 22)

## Inicio rápido (desarrollo)

Arranca **backend y frontend** a la vez. El proxy de Vite reenvía `/api` y `/health` al backend para que las cookies HTTPOnly de sesión funcionen en el mismo origen.

### Backend

```bash
cd backend
# Si moviste/renombraste el repo y ves "bad interpreter", recrea el entorno:
# rm -rf .venv
python3 -m venv .venv
.venv/bin/python -m pip install -e ".[dev]"
.venv/bin/alembic upgrade head
.venv/bin/uvicorn reservas_app.main:app --reload --port 8000
```

Por defecto usa SQLite en `backend/reservas.db` (`DATABASE_URL=sqlite:///./reservas.db`).

### Frontend

```bash
cd frontend
npm install
npm run dev    # http://localhost:5173
```

## Flujo admin inicial

1. Abrir http://localhost:5173/register — crear el primer administrador (solo disponible si no hay admins)
2. Tras el registro, redirige a `/admin/onboarding`
3. Completar el wizard: restaurante, mesas (editor Konva), turnos y calendario
4. Gestionar reservas en `/admin/reservas` o `/admin/calendario`

Sesiones posteriores: http://localhost:5173/login

## Rutas del frontend

| Ruta | Función |
|------|---------|
| `/` | Inicio con enlace a reservar |
| `/reservar` | Wizard público: fecha → turno/datos → confirmación |
| `/login` | Inicio de sesión admin |
| `/register` | Registro del primer admin |
| `/admin` | Resumen, estado onboarding, reabrir configuración |
| `/admin/reservas` | Listado, crear, editar fecha/turno, cancelar |
| `/admin/calendario` | Vista mensual con detalle por día |
| `/admin/onboarding` | Wizard de configuración inicial |

## API REST

Base: `http://localhost:8000` (dev) o mismo origen vía nginx (Docker).

| Prefijo | Auth | Función |
|---------|------|---------|
| `GET /health` | — | Healthcheck |
| `/api/v1/auth/*` | cookies | Registro del primer admin, login, logout, `/me` |
| `/api/v1/onboarding/*` | admin | Configuración inicial (restaurante, mesas, turnos, calendario) |
| `/api/v1/admin/*` | admin | CRUD de reservas, reabrir onboarding |
| `/api/v1/public/*` | — | Info del restaurante, disponibilidad, crear reserva |

### Endpoints públicos (sin auth)

| Método | Ruta | Función |
|--------|------|---------|
| `GET` | `/api/v1/public/restaurant` | Info del restaurante |
| `GET` | `/api/v1/public/disponibilidad` | Turnos disponibles (`fecha`, `personas`) |
| `POST` | `/api/v1/public/reservas` | Crear reserva |

Rate limit en memoria por IP: `PUBLIC_RATE_LIMIT_REQUESTS` (default 20) en ventana de `PUBLIC_RATE_LIMIT_WINDOW_SECONDS` (default 60 s).

## Desarrollo

### Backend

```bash
cd backend
.venv/bin/pytest          # 106 tests
.venv/bin/ruff check .
.venv/bin/mypy
```

### Frontend

```bash
cd frontend
npm run check
npm run build
```

## Arquitectura

```
reservas-restaurante/
├── backend/              # FastAPI, SQLAlchemy, Alembic
├── frontend/             # SvelteKit 2 + TypeScript
├── deploy/nginx/         # Config nginx para Docker
├── docs/                 # Documentación del proyecto
├── docker-compose.yml    # Stack nginx + backend + frontend
├── version-pseint/       # Legado PSeInt (referencia, no ejecutable)
└── version-python-cli/   # Legado Python CLI (referencia, no ejecutable)
```

## CI

GitHub Actions (`.github/workflows/ci.yml`) en push y pull requests a `main`:

- Backend: ruff, mypy, pytest (Python 3.10–3.12), migraciones Alembic
- Frontend: `npm run check`, `npm run build` + artifact del build
- Docker: `docker compose build` tras los jobs anteriores

## Despliegue (Docker)

Stack con nginx como reverse proxy (mismo origen para cookies de sesión):

```bash
# Desde la raíz del repo
docker compose up --build -d
# App en http://localhost:8080
```

### Variables de entorno

**Docker** (archivo `.env` en la raíz, opcional):

| Variable | Default | Uso |
|----------|---------|-----|
| `APP_PORT` | `8080` | Puerto publicado por nginx |
| `APP_ORIGIN` | `http://localhost:8080` | `ORIGIN` del frontend + `CORS_ORIGINS` del backend |
| `SESSION_COOKIE_SECURE` | `false` | `true` en HTTPS |

**Backend** (dev o producción):

| Variable | Default (dev) | Uso |
|----------|---------------|-----|
| `DATABASE_URL` | `sqlite:///./reservas.db` | Conexión SQLAlchemy |
| `CORS_ORIGINS` | `http://localhost:5173,...` | Orígenes permitidos (separados por coma) |
| `SESSION_COOKIE_SECURE` | `false` | Cookie solo por HTTPS |
| `SESSION_TTL_HOURS` | `168` | Duración de sesión admin |
| `PUBLIC_RATE_LIMIT_REQUESTS` | `20` | Peticiones máx. por IP en API pública |
| `PUBLIC_RATE_LIMIT_WINDOW_SECONDS` | `60` | Ventana del rate limit |

La base SQLite en Docker persiste en el volumen `backend-data`.
