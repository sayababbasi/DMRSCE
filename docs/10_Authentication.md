# 10 — Authentication & Security

## Overview
DM-RSCE uses **JWT (JSON Web Tokens)** for stateless authentication. The token is:
1. Generated on login by the backend
2. Stored in a **browser cookie** by the frontend
3. Sent on every API request via `Authorization: Bearer <token>` header
4. Verified by the backend on every protected route

---

## Files Involved

| File | Role |
|------|------|
| `backend/app/api/auth.py` | All auth endpoints + token logic |
| `backend/app/core/config.py` | JWT settings (secret, algorithm, expiry) |
| `frontend/services/auth.ts` | Frontend auth service |
| `frontend/services/api.ts` | Axios interceptor to attach token |
| `frontend/contexts/AppContext.tsx` | Global auth state management |

---

## Registration Flow (Signup)

```
User fills signup form
       ↓
POST /api/auth/signup
       ↓
Validate unique username & email (DB query)
       ↓
Hash password with bcrypt (passlib)
       ↓
bcrypt generates salt + hashes password
       ↓
Store User record in PostgreSQL
       ↓
Return: { message, username, email }
```

**Why bcrypt?**
- Bcrypt is one-way — passwords cannot be reversed
- It automatically includes a random salt
- Has adjustable cost factor (default 12 rounds)
- Maximum input is 72 bytes (bcrypt limitation — enforced in code)

---

## Login Flow

```
User enters username + password
       ↓
POST /api/auth/login
       ↓
Query User by username
       ↓
verify_password(plain, hashed) → bcrypt.checkpw()
       ↓
If valid: Create JWT payload
{
  "sub": username,
  "user_id": id,
  "iat": issued_at_timestamp,
  "exp": expiry_timestamp
}
       ↓
jwt.encode(payload, SECRET_KEY, algorithm="HS256")
       ↓
Return { access_token: "eyJ...", token_type: "bearer" }
       ↓
Frontend saves token to cookie: document.cookie = "access_token=eyJ..."
```

---

## Token Structure (JWT)

A JWT has 3 parts separated by dots: `header.payload.signature`

**Header:**
```json
{ "alg": "HS256", "typ": "JWT" }
```

**Payload (claims):**
```json
{
  "sub": "john",
  "user_id": 1,
  "iat": 1700000000,
  "exp": 1700086400
}
```

**Signature:**
`HMACSHA256(base64(header) + "." + base64(payload), SECRET_KEY)`

The signature is verified on every request to ensure the token wasn't tampered with.

---

## Request Authentication Flow

```
Frontend makes API call
       ↓
Axios interceptor reads cookie: getCookie('access_token')
       ↓
Adds header: Authorization: Bearer <token>
       ↓
Backend receives request
       ↓
get_current_user_dependency() checks:
  1. HTTPBearer (Swagger UI) credentials
  2. Authorization header (frontend calls)
       ↓
decode_token(token):
  - jwt.decode with verify_exp=True, leeway=60s
  - Extracts "sub" (username)
       ↓
Query User by username from DB
       ↓
Check user.is_active
       ↓
Return User object (used in route handler)
```

---

## Token Verification (decode_token function)

```python
payload = jwt.decode(
    token_clean,
    settings.jwt_secret_key,
    algorithms=["HS256"],
    options={"verify_exp": True, "verify_signature": True, "leeway": 60}
)
```

- **verify_exp=True:** Rejects expired tokens
- **verify_signature=True:** Rejects tampered tokens
- **leeway=60:** 60-second tolerance for clock skew between client/server

**Error Handling:**
- `ExpiredSignatureError` → 401 "Token expired"
- `InvalidTokenError` → 401 "Invalid token"
- Missing token → 401 "Authentication required"

---

## Logout Flow

The backend `/api/auth/logout` just returns a success message. The real logout happens on the **frontend** — it deletes the `access_token` cookie.

```javascript
// Frontend logout
document.cookie = "access_token=;expires=Thu, 01 Jan 1970 00:00:00 UTC;path=/;"
```

**Why stateless logout?**
No server-side session store needed. The token becomes invalid after its expiry time. This is a trade-off in JWT design — tokens cannot be truly "invalidated" before expiry without a token blacklist.

---

## Protected Routes Middleware

Every protected route uses `Depends(get_current_user_dependency)`:

```python
@router.post("/process")
async def process_video(
    payload: VideoRequest,
    current_user: User = Depends(get_current_user_dependency)
):
    ...
```

FastAPI automatically calls `get_current_user_dependency` before the route handler. If it raises `HTTPException(401)`, the request is rejected.

---

## Configuration

From `config.py`:
```python
jwt_secret_key = os.getenv("JWT_SECRET_KEY", "local-dev-secret-key-change-in-production")
jwt_algorithm = "HS256"
jwt_access_token_expire_minutes = 1440  # 24 hours
```

**IMPORTANT:** The secret key MUST be changed in production. The default value is insecure.

---

## Security Features

| Feature | Implementation |
|---------|---------------|
| Password hashing | bcrypt with automatic salting |
| Token signing | HMAC-SHA256 |
| Token expiry | 24 hours (configurable) |
| Clock skew tolerance | 60 seconds |
| Inactive account check | `user.is_active` verified on every request |
| CORS protection | Only whitelisted origins allowed |
| No cloud data leakage | All models run locally |

---

## Frontend State Management (Auth)

The `AppContext.tsx` maintains:
- `isAuthenticated: boolean`
- `user: User | null`

On app load (`useEffect`):
1. Check if `access_token` cookie exists
2. If yes → call `GET /api/auth/me` to verify token
3. If valid → set `isAuthenticated = true` and `user = {username, email, id}`
4. If invalid → clear auth state

**Auto-redirect on 401:**
The Axios response interceptor in `api.ts` automatically:
1. Deletes the `access_token` cookie
2. Redirects to `/auth/login` if a 401 is received
