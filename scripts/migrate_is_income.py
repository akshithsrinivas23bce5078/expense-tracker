import os
import sys
import shutil
from sqlalchemy import text

# Ensure project root is on sys.path so `from app import app, db` works
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from app import app, db


def backup_db(project_root):
    src = os.path.join(project_root, 'expenses.db')
    if os.path.exists(src):
        dst = src + '.bak'
        print(f'Backing up {src} -> {dst}')
        shutil.copy2(src, dst)
    else:
        print(f'No DB file found at {src} — skipping file backup')


def column_exists(conn, table, column):
    rows = conn.execute(text(f"PRAGMA table_info({table})")).fetchall()
    names = [r[1] for r in rows]
    return column in names


def run_migration():
    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    backup_db(project_root)

    with app.app_context():
        with db.engine.begin() as conn:
            if not column_exists(conn, 'expense', 'is_income'):
                print('Adding column `is_income` to expense table...')
                conn.execute(text('ALTER TABLE expense ADD COLUMN is_income BOOLEAN NOT NULL DEFAULT 0;'))
            else:
                print('Column `is_income` already exists.')

            print('Converting negative amounts to positive and marking as income...')
            result = conn.execute(text('UPDATE expense SET is_income = 1, amount = -amount WHERE amount < 0;'))
            try:
                updated = result.rowcount
            except Exception:
                updated = None
            print(f'Updated rows (set is_income=1 and amount=abs(amount)): {updated}')

            # Verification counts
            incomes_count = conn.execute(text('SELECT COUNT(*) FROM expense WHERE is_income = 1')).fetchone()[0]
            total_rows = conn.execute(text('SELECT COUNT(*) FROM expense')).fetchone()[0]
            print(f'Total rows: {total_rows}, income rows: {incomes_count}')

    print('Migration finished. Please restart the Flask app.')


if __name__ == '__main__':
    run_migration()
