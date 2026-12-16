from pathlib import Path

import psycopg
from dotenv import load_dotenv
import os

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise ValueError("DATABASE_URL is missing")


def setup_database():
    with psycopg.connect(DATABASE_URL, connect_timeout=10) as conn:
        with conn.cursor() as cur:

            cur.execute("""
                CREATE SCHEMA IF NOT EXISTS helpdesk;
            """)

            cur.execute("""
                CREATE TABLE IF NOT EXISTS helpdesk.employees (
                    employee_id VARCHAR(10) PRIMARY KEY,
                    full_name VARCHAR(100) NOT NULL,
                    department VARCHAR(50) NOT NULL,
                    designation VARCHAR(100) NOT NULL,
                    email VARCHAR(150) UNIQUE NOT NULL,
                    joining_date DATE NOT NULL,
                    role VARCHAR(20) NOT NULL DEFAULT 'employee'
                        CHECK (role IN ('employee', 'hr', 'it'))
                );
            """)

            cur.execute("""
                CREATE TABLE IF NOT EXISTS helpdesk.leave_balances (
                    employee_id VARCHAR(10) PRIMARY KEY
                        REFERENCES helpdesk.employees(employee_id),
                    annual_leave INTEGER NOT NULL CHECK (annual_leave >= 0),
                    sick_leave INTEGER NOT NULL CHECK (sick_leave >= 0),
                    casual_leave INTEGER NOT NULL CHECK (casual_leave >= 0)
                );
            """)

            cur.execute("""
                CREATE TABLE IF NOT EXISTS helpdesk.it_assets (
                    asset_id VARCHAR(20) PRIMARY KEY,
                    employee_id VARCHAR(10) NOT NULL
                        REFERENCES helpdesk.employees(employee_id),
                    asset_type VARCHAR(50) NOT NULL,
                    model VARCHAR(100) NOT NULL,
                    status VARCHAR(30) NOT NULL DEFAULT 'Assigned'
                );
            """)

            cur.execute("""
                CREATE TABLE IF NOT EXISTS helpdesk.tickets (
                    ticket_id INTEGER GENERATED ALWAYS AS IDENTITY
                        PRIMARY KEY,
                    employee_id VARCHAR(10) NOT NULL
                        REFERENCES helpdesk.employees(employee_id),
                    category VARCHAR(20) NOT NULL
                        CHECK (category IN ('HR', 'IT')),
                    subject VARCHAR(200) NOT NULL,
                    description TEXT NOT NULL,
                    status VARCHAR(30) NOT NULL DEFAULT 'Open',
                    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                );
            """)

            employees = [
                ("E101", "Aarav Sharma", "Engineering", "Developer",
                 "aarav@example.com", "2024-01-15", "employee"),
                ("E102", "Priya Verma", "Marketing", "Marketing Analyst",
                 "priya@example.com", "2023-06-10", "employee"),
                ("E103", "Rohan Gupta", "Engineering", "QA Engineer",
                 "rohan@example.com", "2024-03-20", "employee"),
                ("E104", "Sneha Singh", "Human Resources", "HR Manager",
                 "sneha@example.com", "2022-05-12", "hr"),
                ("E105", "Arjun Mehta", "IT", "IT Administrator",
                 "arjun@example.com", "2023-08-01", "it"),
            ]

            cur.executemany("""
                INSERT INTO helpdesk.employees
                (employee_id, full_name, department, designation,
                 email, joining_date, role)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (employee_id) DO NOTHING;
            """, employees)

            leave_balances = [
                ("E101", 15, 6, 4),
                ("E102", 12, 5, 3),
                ("E103", 8, 4, 2),
                ("E104", 18, 7, 5),
                ("E105", 10, 3, 2),
            ]

            cur.executemany("""
                INSERT INTO helpdesk.leave_balances
                (employee_id, annual_leave, sick_leave, casual_leave)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (employee_id) DO NOTHING;
            """, leave_balances)

            assets = [
                ("AST001", "E101", "Laptop", "Dell Latitude 5440"),
                ("AST002", "E102", "Laptop", "Lenovo ThinkPad E14"),
                ("AST003", "E103", "Laptop", "HP ProBook 440"),
                ("AST004", "E104", "Laptop", "Dell Latitude 5430"),
                ("AST005", "E105", "Laptop", "Lenovo ThinkPad T14"),
                ("AST006", "E102", "Monitor", "Dell P2422H"),
            ]

            cur.executemany("""
                INSERT INTO helpdesk.it_assets
                (asset_id, employee_id, asset_type, model)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (asset_id) DO NOTHING;
            """, assets)

            cur.execute("SELECT COUNT(*) FROM helpdesk.employees")
            print("Employees:", cur.fetchone()[0])

            cur.execute("SELECT COUNT(*) FROM helpdesk.leave_balances")
            print("Leave balances:", cur.fetchone()[0])

            cur.execute("SELECT COUNT(*) FROM helpdesk.it_assets")
            print("IT assets:", cur.fetchone()[0])

            cur.execute("SELECT COUNT(*) FROM helpdesk.tickets")
            print("Tickets:", cur.fetchone()[0])

    print("Database setup completed successfully.")


if __name__ == "__main__":
    setup_database()