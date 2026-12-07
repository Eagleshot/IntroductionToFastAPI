# Part 2: Securing, Connecting & Deploying Your API 🔐
In part 1, you built a shopping list API. But it only runs on your own computer, and anyone who can reach it can read and delete everything. In this part, we finish the project:

1.  **Users and login:** Everyone gets their own account and can only see their own items.
2.  **Frontend:** A web page for the API, built with the help of AI, and checked by you.
3.  **Deployment:** The API runs on the internet, with HTTPS.

# 0. Setup
Get the newest version of this repository and install the new packages (in your virtual environment):

```bash
pip install -r requirements.txt
```

New in `requirements.txt`:
*   `pwdlib[argon2]`: hashes passwords with argon2.
*   `pyjwt`: creates and checks access tokens (JWT).
*   `python-dotenv`: loads secrets from a `.env` file.

For exercise 3, you need a free account on [FastAPI Cloud](https://fastapicloud.com).

# 1. Exercise 1: Users and Login
This is how login works with our API:

```
1. POST /users   {"username": "anna", "password": "..."}     -> password is stored as argon2 hash
2. POST /token   username=anna&password=...                  -> {"access_token": "eyJhbGci...", "token_type": "bearer"}
3. GET  /items   Header "Authorization: Bearer eyJhbGci..."  -> only Anna's items
```

The **access token** is a JWT (JSON Web Token): a small piece of data that says "this is anna, valid until 14:30", **signed** with a secret key that only the server knows. The client sends it with every request. The server checks the signature and knows who is asking, without asking for the password again. If someone changes the token, the signature no longer matches.

### 1.1 Start
Create a new folder and copy your `main.py` from part 1 into it (the version with the `Item` model). Like in part 1, we keep all data in memory, in normal Python dictionaries.

> [!IMPORTANT]
> Because of `--reload`, the server restarts every time you save `main.py`, and **all users are gone**. Your token from before is still correctly signed, but the user no longer exists, so you get `401`. Simply register again.

### 1.2 The Secret Key
The tokens are signed with a secret key. Anyone who knows it can create tokens for any user, so it must **never** be in your code or on GitHub. Instead, it is stored in an **environment variable**. This is true for all configuration: the code is the same on your computer and on the server, but the configuration differs (secret key, database URL, allowed origins). For development, we put it into a file called `.env` next to `main.py`, which is loaded when the app starts:

```bash
# .env (generate your own key with: python -c "import secrets; print(secrets.token_hex(32))")
SECRET_KEY=3f6c1e...
```

```python
import os
# Renamed, because FastAPI also has a "Path" (for path parameters) that would overwrite this one
from pathlib import Path as FilePath
from dotenv import load_dotenv

load_dotenv(FilePath(__file__).parent / ".env")

SECRET_KEY = os.getenv("SECRET_KEY")
if not SECRET_KEY:
    raise RuntimeError("SECRET_KEY is not set. Copy .env.example to .env and set a random value.")
```

If `SECRET_KEY` is missing, the app refuses to start ("fail loudly"), instead of silently running with an insecure default value that nobody notices.

Make sure `.env` is listed in your `.gitignore`! Commit a file `.env.example` with a placeholder instead (see [`auth/.env.example`](auth/.env.example)), so others know which variables they need. On the server, you set the variables in the dashboard or CLI of the hosting provider (exercise 3).

> [!WARNING]
> Bots search public GitHub repositories for secrets and misuse leaked keys within minutes. Deleting the file in a later commit doesn't help: it is still in the Git history. A leaked secret must be **replaced** with a new one.

### 1.3 Data and Models
Replace the `items` list with two dictionaries: one for the users, and one shopping list per user:

```python
users: dict[str, str] = {}         # username -> password hash
items: dict[str, list[Item]] = {}  # username -> shopping list of this user
```

And add these models:

```python
class UserCreate(BaseModel):
    """Data sent by the client to register a new user."""
    username: str = Field(min_length=3, max_length=30)
    password: str = Field(min_length=8, max_length=128)

class User(BaseModel):
    """User as returned by the API. Never return the password hash!"""
    username: str

class Token(BaseModel):
    """Response of the login endpoint (the format is defined by the OAuth2 standard)."""
    access_token: str
    token_type: str = "bearer"
```

Why is there a maximum length for the password? (Hint: hashing is slow on purpose.)

### 1.4 Register: `POST /users`
`pwdlib` generates the salt, hashes with argon2 and stores everything in one string:

```python
from pwdlib import PasswordHash

password_hash = PasswordHash.recommended()

hashed = password_hash.hash("secret-password")    # "$argon2id$v=19$m=65536,t=3,p=4$..."
password_hash.verify("secret-password", hashed)   # True
```

**Your task:** Write `POST /users`. It stores the **hash** of the password in `users`, creates an empty list in `items` for the new user, and returns a `User` with status `201`. If the username is already taken, return `409 Conflict`.

### 1.5 Login: `POST /token`
This function creates a token for a user:

```python
from datetime import datetime, timedelta, timezone
import jwt

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

def create_access_token(username: str) -> str:
    """Create a signed token (JWT) that proves that the client is logged in as this user."""
    expires = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {"sub": username, "exp": expires}  # "sub" = subject: who the token is about
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
```

**Your task:** Write `POST /token`. The OAuth2 standard says that username and password are sent as **form data**, not JSON. FastAPI has a ready-made class for this:

```python
from fastapi.security import OAuth2PasswordRequestForm

@app.post("/token")
def login(form: Annotated[OAuth2PasswordRequestForm, Depends()]) -> Token:
    # form.username and form.password contain the data sent by the client
    ...
```

Check the password with `password_hash.verify(...)` and return a `Token`. If the user does not exist or the password is wrong, return `401` with the header `{"WWW-Authenticate": "Bearer"}`.

> [!TIP]
> Use the **same** error message for "unknown user" and "wrong password". Otherwise attackers can find out which usernames exist.
>
> Bonus question: for unknown users, your endpoint answers much faster than for wrong passwords. Why? And why is that a problem?

### 1.6 Who Is Asking? `get_current_user`
Remember dependencies from part 1? This one reads the token from the `Authorization` header, checks it and returns the username. If anything is wrong, the endpoint is never called:

```python
from fastapi import status
from fastapi.security import OAuth2PasswordBearer

# Tells FastAPI (and Swagger UI) that clients get a token from /token
# and send it in the header "Authorization: Bearer <token>".
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

def get_current_user(token: Annotated[str, Depends(oauth2_scheme)]) -> str:
    """Dependency: return the username of the logged in user, or respond with 401."""
    try:
        # Checks the signature and the expiry date. Always pass the allowed algorithms!
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except jwt.InvalidTokenError:
        payload = {}

    username = payload.get("sub")
    if username not in users:  # Invalid token, or the user no longer exists
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return username

CurrentUser = Annotated[str, Depends(get_current_user)]
```

### 1.7 Only Your Own Items
Now every endpoint with a parameter `username: CurrentUser` requires a login, and knows who is asking:

```python
@app.get("/items")
def list_items(username: CurrentUser) -> list[Item]:
    """List the items of the logged in user."""
    return items[username]
```

**Your task:**
1.  Change all item endpoints so that they require a login and only use the list `items[username]`.
2.  Add `GET /users/me`, which returns the logged in user.

> [!IMPORTANT]
> Being logged in is not enough: every user may only access **their own** data. Here, this is easy because every user has their own list. In a real database, all items are usually in one table, and you have to check the owner in **every** query (`... WHERE user_id = ?`). Forgetting this is one of the most common security bugs in APIs: user B is logged in and simply requests `/items/5`, which belongs to user A.

### 1.8 Try It Out
1.  Open `/docs`, register two users and click **Authorize** (top right) to log in as the first one. Swagger UI now sends the token with every request.
2.  Create some items, then log in as the second user. Can you see, get or delete the items of the first user?
3.  Get a token from `/token` and paste it into [jwt.io](https://jwt.io). The content is readable by anyone: a JWT is **signed, not encrypted**. Never put secrets into it. (Only do this with test tokens!)

**Bonus:**
*   Set `ACCESS_TOKEN_EXPIRE_MINUTES = 1` and see what happens after one minute.
*   Run the tests in [`auth/test_main.py`](auth/test_main.py) against your code (copy the file next to your `main.py` and run `pytest`). They check, for example, that user B can't delete user A's items, and that forged tokens are rejected.

# 2. Exercise 2: Frontend with AI
A web page is just another client of your API. In part 1, you called the API from Python with `requests`. A web page does the same with JavaScript and `fetch`: send a request, get JSON back, show it. The difference is that the **browser** adds some security rules, because it runs code from websites you don't control. You will meet two of them in this exercise. Writing a (good looking) frontend by hand takes a lot of time, and needs some knowledge of HTML, CSS and JavaScript. Since we unfortunately only have limited time, and frontend development is not the focus of our studies, we are going to cheat a little bit: You can use AI of your choice (FHGR Chat, Claude, ChatGPT, ...).  It works pretty well for prototypes and frontends, because you immediately see if the page works. There are even tools like [lovable](https://lovable.dev/), that are tuned to generade good-looking frontends. The risk: the code **looks** right and **works** in the demo, but has security holes, uses outdated patterns, or you no longer understand your own code. Here is what you can do:

1.  **Give the AI a precise contract.** Your API already describes itself: open `http://127.0.0.1:8000/openapi.json`. This is the same description Swagger UI uses, and it is perfect for an AI.
2.  **Work in small steps** and test after each one.
3.  **Review the code like a pull request from a colleague.** You are responsible for the code you use, no matter who wrote it (however it is difficult if you don't understand it).

There are also libraries that can generate interactive web pages for you in plain Python (e.g. [NiceGUI](https://nicegui.io)) or [Streamlit](https://streamlit.io). 

### 2.1 Generate
Use a prompt like this (just an example):

```
Write a single file index.html (HTML, CSS and vanilla JavaScript, no frameworks,
no build step) for the API described by the OpenAPI specification below.
Features: register, log in, show the shopping list of the logged in user,
add items, delete items, log out. The API runs at http://127.0.0.1:8000.

<paste the content of openapi.json here>
```

### 2.2 CORS
Serve the generated file in a second terminal, with a simple web server and open `http://localhost:5500`:

```bash
python -m http.server 5500
```

Try to log in. It fails. Open the developer tools (`F12`) → **Console**. You see an error like this:

```
Access to fetch at 'http://127.0.0.1:8000/token' from origin 'http://localhost:5500'
has been blocked by CORS policy
```

The page comes from `http://localhost:5500`, the API is at `http://127.0.0.1:8000`: a different **origin**. An origin is scheme + host + port, and all three must be equal:

| Page | API | Same origin? |
|---|---|---|
| `http://localhost:8000` | `http://localhost:8000/items` | ✅ |
| `http://localhost:5500` | `http://localhost:8000/items` | ❌ different port |
| `http://localhost:8000` | `http://127.0.0.1:8000/items` | ❌ different host |
| `https://myapp.com` | `http://myapp.com/items` | ❌ different scheme |

By default, the browser does not allow JavaScript on a page to read responses from another origin (**same-origin policy**). Otherwise any website you visit could call your online banking or your e-mail in the background, with your login, and read the answer. With **CORS** (Cross-Origin Resource Sharing), the API can tell the browser in a response header which other origins are allowed (`Access-Control-Allow-Origin: http://localhost:5500`). FastAPI does this for you:

```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5500", "http://127.0.0.1:5500"],
    allow_methods=["*"],
    allow_headers=["*"],
)
```

Restart the API and log in again. Now it works. Open the developer tools → **Network** and add an item: before the `POST`, the browser sends an `OPTIONS` request to ask the API whether this origin may send a request with an `Authorization` header (a **preflight** request).

*   Why should you not use `allow_origins=["*"]`?
*   CORS is enforced by the **browser**. Does it protect your API from a Python script or `curl`? What protects your API from those?

### 2.3 XSS and Where to Store the Token
If user input is inserted into the page as HTML, it can contain code. This is called **cross-site scripting (XSS)**:

```js
row.innerHTML = `<td>${item.name}</td>`;   // ❌ item name: <img src=x onerror=alert(1)>
cell.textContent = item.name;              // ✅ always shown as text, never run
```

The injected code runs with the same rights as your page: it can read the token, call the API as the logged in user and change the page. Imagine a shared shopping list where someone else picks the item names. **Rule:** never insert user data with `innerHTML`, use `textContent` (or a framework that escapes automatically).

After the login, the page has to keep the token somewhere. There is no perfect place:

| Where | Survives a reload | Readable by JavaScript (XSS) |
|---|---|---|
| Variable in memory | ❌ | ✅ (only while the page is open) |
| `sessionStorage` | ✅ (until the tab is closed) | ✅ |
| `localStorage` | ✅ (forever) | ✅ |
| `HttpOnly` cookie | ✅ | ❌ (but needs protection against CSRF) |

For our app, `sessionStorage` is a good choice, as long as the page has no XSS problem. And **never** store the **password** in the browser: that's what the token is for.

**Your task:** Add an item named `<img src=x onerror=alert('XSS')>`. Does an alert pop up? If yes - fix it!

### 2.4 Serve the Frontend from FastAPI
After deployment, the API and the frontend should be on the same server. Like in part 1, serve `index.html` at `/` and change the API URL in the JavaScript to a relative one (e.g. `fetch("/items")`). Now the page and the API have the **same origin**: no CORS needed, and it works locally and on the server without changes. See [`deployment/main.py`](deployment/main.py) and [`deployment/index.html`](deployment/index.html).

### 2.5 Example: A Working Frontend
If you get stuck, or want to compare with your own page: [`deployment/index.html`](deployment/index.html) is a complete frontend for this API, served by [`deployment/main.py`](deployment/main.py).

1.  In the folder `part2/deployment`, copy `.env.example` to `.env` and set a random `SECRET_KEY`.
2.  Run `fastapi dev main.py` and open `http://127.0.0.1:8000`.

> [!IMPORTANT]
> Open the page through FastAPI (port `8000`), **not** with `python -m http.server 5500` or VS Code Live Server. Because the API URL is relative, the page sends its requests to the server it came from. On port `5500`, that is the simple web server, which knows nothing about `/users` or `/token` and answers `501 Unsupported method ('POST')`.

Things to look for in the code:
*   **Relative API URL** (`const API_URL = ""`): works locally and after deployment, no CORS needed.
*   **`textContent` instead of `innerHTML`** in `renderItems`: item names are always shown as text.
*   **Token in `sessionStorage`**, the password is never stored or logged.
*   **`apiFetch`** sends the token with every request and goes back to the login form on `401` (e.g. expired token).
*   **`readError`** turns FastAPI's error responses (including `422` validation errors) into readable messages.

# 3. Exercise 3: Deployment
We deploy to [FastAPI Cloud](https://fastapicloud.com), the hosting platform by the team behind FastAPI. It builds a container from your code (like you did with Docker), runs it, and takes care of HTTPS for you.

### 3.1 Prepare
Your folder needs:
*   `main.py` with `app = FastAPI()`
*   `index.html`
*   `requirements.txt` with all packages your app uses:
    ```
    fastapi[standard]
    pwdlib[argon2]
    pyjwt
    python-dotenv
    ```
*   `.gitignore` containing `.env`. FastAPI Cloud doesn't upload the files listed there, so your secret stays on your computer.

Try the production mode locally: `uvicorn main:app --host 0.0.0.0` instead of `uvicorn main:app --reload` (no automatic reload, listens on all network interfaces). `fastapi run main.py` does the same; the [Dockerfile](deployment/Dockerfile) uses it.

### 3.2 Deploy
```bash
fastapi login
fastapi deploy
```

Answer the questions (team, app name). After a minute or two, you get a URL like `https://your-app.fastapicloud.dev`. Open it: it doesn't work! Look at the logs:

```bash
fastapi cloud logs
```

`RuntimeError: SECRET_KEY is not set`: of course, the `.env` file was not uploaded. That's exactly what we want: the app refuses to start without a secret, instead of running with an insecure default.

### 3.3 Set the Secret
Set `SECRET_KEY` as an environment variable in the FastAPI Cloud dashboard (your app → environment variables). Use a **new** random key, not the one from your `.env`. Or do it with the CLI: this generates a new key and passes it directly to FastAPI Cloud, so it never appears on your screen or in your command history (but you can still see it in the dashboard):

```bash
python -c "import secrets; print(secrets.token_hex(32))" | fastapi cloud env set SECRET_KEY --secret --value-stdin
```

The app is redeployed automatically.

### 3.4 Try It Out
1.  Open your URL, register and add some items.
2.  Click the padlock next to the URL and look at the certificate: who issued it? Until when is it valid?
3.  Send your URL to your neighbor. Can they register? Can they see your items?

> [!NOTE]
> After some time without requests, your app is stopped (scale to zero) and started again with the next request. Since all data is only in memory, **all users and items are gone** after a restart or a new deployment (the same is true for files that the app writes to its own disk). With more traffic, the app also runs in several copies at the same time, each with its own memory: you could register on one copy, and the next request lands on another one that doesn't know you (`401`). That's fine for this exercise. For real applications, the data is stored in a separate database service, e.g. [PostgreSQL on Neon](https://fastapicloud.com/docs/integrations/neon-integration/), and the app itself stores nothing ("stateless"). Note that the token would work on every copy: only the secret key is needed to check it.

**Bonus Exercise A: Docker.** Package your app into a Docker container (like you learned with Klims). This way it is portable e.g. if you want to host it on your own server or on another provider.

**Bonus Exercise B: A real database.** Connect a free database (Neon or Supabase) via the FastAPI Cloud dashboard and store users and items there instead of in memory. Now the data survives restarts and the app is more scalable.

# 4. HOLIDAYS (very soon)! 🎄❄️⛄✨🎉
In case I dont see you anymore after class I (already) wish you a merry christmas and happy holidays!

Noel


**Helpful Resources:**
*   [FastAPI Tutorial: Security](https://fastapi.tiangolo.com/tutorial/security/)
*   [FastAPI Cloud Documentation](https://fastapicloud.com/docs/)
*   [OWASP Password Storage Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html)
*   [MDN: Cross-Origin Resource Sharing (CORS)](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/CORS)
