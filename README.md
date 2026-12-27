# Hospital Management Database

A MySQL database with a Streamlit frontend. All data is mock data.

## Requirements

- Python 3.12 or newer
- MySQL Server 8.0.16 or newer (not MariaDB)
- Git

Run every command from the project root.

## 1. Install MySQL and Python

### Windows (PowerShell)

1. Install Python from <https://www.python.org/downloads/>.
2. Install MySQL Server from <https://dev.mysql.com/downloads/mysql/>. During configuration, set a root password and keep port 3306.
3. Add MySQL's `bin` folder to your PATH, for example `C:\Program Files\MySQL\MySQL Server <version>\bin`, then open a new terminal.

### macOS (Homebrew)

```bash
brew install python mysql
brew services start mysql
```

A fresh Homebrew install has no root password. Press Enter when asked for it.

### Linux (Ubuntu)

```bash
sudo apt update
sudo apt install mysql-server python3 python3-venv
sudo systemctl enable --now mysql
```

Ubuntu's `root` account logs in through `sudo`, not a password, so create an admin account for the setup script:

```bash
sudo mysql -e "CREATE USER 'dev_admin'@'localhost' IDENTIFIED BY 'choose-a-password'; GRANT ALL PRIVILEGES ON *.* TO 'dev_admin'@'localhost' WITH GRANT OPTION;"
```

On other distributions, install MySQL (not MariaDB) and follow the same steps.

## 2. Set up Python

### Windows

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

If activation is blocked, run `Set-ExecutionPolicy -Scope Process RemoteSigned` first.

### macOS and Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 3. Create your local config files

### Windows

```powershell
Copy-Item schema/starter.sql.example schema/starter.sql
Copy-Item .streamlit/secrets.toml.example .streamlit/secrets.toml
```

### macOS and Linux

```bash
cp schema/starter.sql.example schema/starter.sql
cp .streamlit/secrets.toml.example .streamlit/secrets.toml
```

Then edit both copies:

- In `schema/starter.sql`, replace every `pick-a-password` with one password of your choice. Use at least 8 characters with upper and lower case letters, a number and a symbol, or MySQL may reject it.
- In `.streamlit/secrets.toml`, set `password` to that same password, and set `admin_password`.

Git ignores both files. Do not commit them or include them in a zip.

## 4. Create the database

### Windows (PowerShell)

```powershell
Get-Content schema/starter.sql | mysql -u root -p
python scripts/apply.py
```

### macOS and Linux

```bash
mysql -u root -p < schema/starter.sql
python scripts/apply.py
```

### Ubuntu, if root has no password login

```bash
sudo mysql < schema/starter.sql
python scripts/apply.py --user dev_admin
```

`apply.py` asks for the admin account's MySQL password.

## 5. Add mock data and run the app

With the virtual environment active:

```bash
python scripts/seed.py
streamlit run main.py
```

The mock accounts include `admin1`, `doctor1`, `nurse1` and `patient1`. Their password is `Password123!`.

## Everyday use

Activate the virtual environment (step 2), then run `streamlit run main.py`.

## After a schema change

This **deletes all data** in the database, then rebuilds it. On Linux, add `--user dev_admin` to the first command.

```bash
python scripts/apply.py --reset
python scripts/seed.py
```

To replace only the data, run `python scripts/seed.py --reset`.

## Troubleshooting

| Problem | Fix |
| --- | --- |
| `ERROR 1819` password policy | Choose a stronger password in both files, then run `starter.sql` again. |
| `mysql` is not recognized | Add MySQL's `bin` folder to your PATH. |
| `Access denied for user 'hospital_user'` | Make the passwords in `starter.sql` and `secrets.toml` match, then run `starter.sql` again. |
| `Access denied for user 'root'` on Linux | Use `--user dev_admin`. |
| `Can't connect to MySQL server` | Start the MySQL service. |
| `already has tables` | Use `apply.py --reset`. |