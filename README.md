# MFA Portal

A web-based two-factor authentication portal for the CSCI 310 Cybersecurity Final Project. The public homepage and login form are present; Username and password verification implemented; Lamport Hash Chain OTP MFA implemented.
- Factor 1 (something you know): username and password, with passwords stored as
salted Argon2id hashes.
- Factor 2 (something you have): a one-time code from the Lamport hash chain scheme. A small command-line program ('scripts/otp_token.py') plays the role
of the user's separate authentication device.

Stack: React + TypeScript (Vite) frontend, FastAPI backend, SQLite database.

## Requirements
- Python 3.11 or newer
- [Bun](https://bun.sh/) for the frontend
- Optional: [uv](https://docs.astral.sh/uv/) helps with managing the Python environment

## Step-by-step for Setup
For Windows, open Powershell Terminal 1
- Use a folder in your user profile:    cd $env:USERPROFILE
- Create a new directory for the simulation (you name it):  mkdir MFA-test-area
- Move into directory:      cd MFA-test-area
- Pull git clone from github: git clone https://github.com/QuestionableSpark/CybersecurityFinalProjectMFA fresh-test
- Move into the fresh test folder:  cd fresh-test
- Move into the python venv (virtual environment):    python -m venv venv
- If denied, use the following to get around block:     Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
- Activate the venv script:     venv\Scripts\Activate.ps1
- Install needed software (run twice if blocked by Windows):      pip install fastapi uvicorn argon2-cffi
- Run the main api app:     uvicorn api.main:app --reload

Open Powershell Terminal 2
- Change directories into your USERPROFILE, test area, fresh test, and client folder:              cd Users\(your user folder)\MFA-test-area\fresh-test\client
- Install software within client:   bun install
- Run the host by either:     bun run dev
Or:         bun run vite --host 127.0.0.1
- Both commands work, Vite just proxies '/api' to FastAPI
- Clicking on the http://127.0.0.1:5173/ will open the simulation in a browser.
- The database is created automatically in data/auth.db and is ignored by git. You can move its location by setting "MFA_DB_PATH".
- Use Ctrl-C to stop both bun and uvicorn.

## Using the Simulation Portal (demo walkthrough)
1. Home Page: Describes the project simulation as an MFA Portal.
2. Register Page: Allows for the creation of a new account. Username can be 5-32 characters consisting of letters, numbers, and "_ . -". Passwords can be 8-64 characters and consisting of letters, number, and many symbols. When the registration is complete, the screen will show a 64 character hex secret code. COPY THAT CODE INTO A SEPARATE TEXT FILE! It is only shown once upon registration and the server never stores it. This is an important security feature.
3. Login Page 
Step 1: Enter your username and password. The password entered at registration is stored in an ecrypted Argon2id has with a random salt. If the password entered matches the stored password, a prompt will appear asking for a one-time code and shows a code number value(between 1-100).
4. Enroll the token: In a new terminal (Terminal 3) enter into the repository directory via: cd Users\(your user folder)\MFA-test-area\fresh-test.
Then run the script acting as a second device for MFA:  python scripts/otp_token.py
Enter your username when asked, then it will ask for the code number shown on the portal login screen. Input the whole number value (between 1-100) and press enter. If the code number matches, it will produce the Lamport Hash Chain One-time code.
5. Login Page
Step 2: Simply copy the one-time code from Terminal 3, and enter it into the provided text box. Clicking verify will either result in a successful sign in, or a failure/error message.

## Layout

- `client/`: React login, registration, and signed-in views.
- `api/`: FastAPI login endpoints, SQLite schema, and authentication stubs.
- `api/main.py`: FastAPI routes and request validation.
- `api/auth.py`: Password hashing, user creation, challenges, second-factor verification, and sessions.
- `api/lamport.py`: hash chain generation and verification (hex strings only) with raw bytes hashed.
- `api/db.py`: SQLite schema that defined `users`, `challenges`, and `sessions`.
- `data/auth.db`: local SQLite database, created at API startup and ignored by Git. Set `MFA_DB_PATH` to change its location.
- `scripts/otp_token.py`: the simulated hardware token representing a second device. Has no connection to the server, relies on the SHA-256 hash
- `List of Sources.txt`: references used for implementation.

The `users` table has a `password_hash` field intended for a salted, self-describing password hash (such as Argon2's PHC encoding). No accounts or plaintext passwords are created. `POST /api/auth/login` and `POST /api/auth/verify-otp` currently return HTTP 501; the form reports that credentials were not checked. Do not treat this prototype as an access-control boundary. The second-factor scheme, challenge state, sessions, and the course analysis report remain to be implemented as part of the project.

## Known Limitations
- Developed in plain HTTP, so session cookies have no "Secure" flag. Also means traffic is not encrypted.
- The secret code crosses the network at registration, ideally it would be distributed differently
- The token keeps its secret code in a plaintext file, since real tokens use tamper-resistant hardware that is difficult to reproduce on software only
- Registration is open to anyone who can reach the server.

## Authors
Nicholas Knebel, Kai Aweau, and Jose Vasquez