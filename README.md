# Smart ATM Machine

A multi-language **Smart Accessible ATM** project built with Python, featuring both a **Desktop Application (Tkinter)** and a **Web Portal (Flask)** with a modern dark purple & white UI.

## Features
- **Two Interfaces:** Desktop app (`ATM.PY`) and browser-based web app (`app.py`) with a persistent left sidebar.
- **Multi-Language Support:** English, Hindi, and Marathi.
- **Secure Login:** Account number and 4-digit PIN authentication with a 3-attempt lock.
- **Banking Operations:**
  - Check available balance
  - Deposit money
  - Withdraw money (with a ₹5,000 per-transaction limit)
  - Mini statement / recent transactions
  - Change 4-digit PIN
- **UPI QR Payment:** Dynamic QR code generation for compatible UPI apps.
- **SQLite Database:** Local persistence for accounts and transaction history.
- **Voice Assistance (Desktop):** Spoken guidance using `pyttsx3`.

## Project Files
- `app.py` — Flask web application with dark purple & white sidebar dashboard
- `ATM.PY` — Tkinter desktop ATM application

## Demo Accounts
| Account No | Name | PIN | Initial Balance |
| :--- | :--- | :--- | :--- |
| `1001` | Rajukar Sir | `1234` | ₹10,000 |
| `1002` | Vaishanvi Mam | `2345` | ₹15,000 |
| `1003` | Ranjana | `3456` | ₹20,000 |
| `1004` | Vinita | `4567` | ₹25,000 |
| `1005` | Rajeshree | `5678` | ₹30,000 |

## Setup & Run

### Install dependencies
```bash
pip install flask qrcode pillow pyttsx3
Run Web App (Browser)
python app.py

Then open http://127.0.0.1:5000 in your browser.

Run Desktop App (Tkinter)
python ATM.PY
Note
Local SQLite database files (.db) are created automatically when you run the app and should not be committed to Git.
Update UPI_ID and PAYEE_NAME in the code before sharing publicly.
---

### 2. GitHub par push karo
`README.md` save karne ke baad VS Code terminal mein yeh commands chalao:

```powershell
git add README.md
git commit -m "Add README documentation"
git push
