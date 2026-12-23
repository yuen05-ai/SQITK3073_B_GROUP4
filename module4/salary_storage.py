"""V3.3 - Run this file inside module4 for a local KL benchmark refresh.
Uses salary_scraper.py next to this file. No requests on import.
"""
import sqlite3
import time
from contextlib import closing
from datetime import datetime, timezone, timedelta
from pathlib import Path
from urllib.robotparser import RobotFileParser

import pandas as pd
import requests
from salary_scraper import BASE, AGENT, JOBS, salary_url, parse_salary

DB = Path(__file__).resolve().parents[1] / "hr_project.db"
KL = timezone(timedelta(hours=8))


def fetch_all():
    jobs = [(dept, role) for dept, names in JOBS.items() for role in names]
    with requests.Session() as session:
        session.headers["User-Agent"] = AGENT + "/1.0 (student project)"
        rules = RobotFileParser()
        response = session.get(BASE + "/robots.txt", timeout=25)
        response.raise_for_status()
        if "user-agent:" not in response.text.lower():
            raise ValueError("Cannot verify robots.txt")
        rules.parse(response.text.splitlines())
        rows = []
        for dept, role in jobs:
            url = salary_url(role)
            if not rules.can_fetch(AGENT, url):
                print("Skipped by robots.txt:", role)
                continue
            time.sleep(max(2, rules.crawl_delay(AGENT) or 0))
            response = session.get(url, timeout=30, allow_redirects=False)
            print(role, "HTTP", response.status_code, "OK" if response.status_code == 200 else "FAILED", flush=True)
            if response.status_code in (401, 403, 429):
                print("Access limited. Stopping.")
                break
            if response.status_code != 200:
                continue
            try:
                result = parse_salary(response.content, role)
                rows.append([dept, role, *result])
            except ValueError as error:
                print(role, error)

    return pd.DataFrame(rows, columns=["department", "role", "low", "average", "high", "note"])


def validate(df):
    df = df.copy()
    for key in ["department", "role", "note"]:
        df[key] = df[key].str.strip()
    expected = {(d, r) for d, names in JOBS.items() for r in names}
    if len(df) != 9 or set(zip(df.department, df.role)) != expected:
        raise ValueError("Missing or duplicate role. Need all 9 KL roles before saving.")
    for key in ["low", "average", "high"]:
        values = pd.to_numeric(df[key], errors="coerce")
        if not ((values > 0) & (values % 1 == 0)).all():
            raise ValueError("Missing or invalid monthly amount")
        df[key] = values.astype("int64")
    if not df.average.between(df.low, df.high).all():
        raise ValueError("Average outside pay range")
    df["pay_status"] = "range_ok"
    boundary = (df.average == df.low) | (df.average == df.high)
    conflict = df.note.str.contains("other amounts", na=False)
    df.loc[boundary | conflict, "pay_status"] = "review"
    df["mapping_status"] = "title_match"
    df.loc[df.role == "Sales Manager", "mapping_status"] = "review"
    df["internal_role"] = df.role.replace({"Human Resource Executive": "HR Executive"})
    df.loc[df.mapping_status == "review", "internal_role"] = None
    df["source_url"] = df.role.map(salary_url)
    return df


def save(df, db=DB):
    df = validate(df)
    now = datetime.now(KL)
    # mode=rw prevents accidental creation of an empty project database.
    with closing(sqlite3.connect(db.as_uri() + "?mode=rw", uri=True, timeout=10)) as con:
        titles = set(con.execute("SELECT DISTINCT Department, JobRole FROM employee"))
        for row in df.itertuples():
            if (row.department, row.internal_role) not in titles:
                df.loc[row.Index, ["mapping_status", "internal_role"]] = ["review", None]

        # One local backup before first installation. Never overwrite a backup.
        if not con.execute("SELECT 1 FROM sqlite_master WHERE name='salary_benchmark'").fetchone():
            backup = db.with_name("hr_before_salary_" + now.strftime("%Y%m%d_%H%M%S_%f") + ".db")
            backup.touch(exist_ok=False)
            with closing(sqlite3.connect(backup)) as dest:
                con.backup(dest)
            print("Local backup (keep private):", backup)

        with con:
            con.execute("BEGIN IMMEDIATE")
            con.execute("""CREATE TABLE IF NOT EXISTS salary_benchmark (
                department TEXT NOT NULL, role TEXT PRIMARY KEY NOT NULL,
                low INTEGER NOT NULL, average INTEGER NOT NULL, high INTEGER NOT NULL,
                note TEXT, pay_status TEXT NOT NULL, mapping_status TEXT NOT NULL,
                internal_role TEXT, source_url TEXT NOT NULL,
                location TEXT NOT NULL DEFAULT 'Kuala Lumpur',
                currency TEXT NOT NULL DEFAULT 'MYR', pay_period TEXT NOT NULL DEFAULT 'month',
                retrieved_at TEXT NOT NULL,
                CHECK(low > 0 AND low <= average AND average <= high)
            )""")
            # Update the latest snapshot by job title. No DELETE or DROP.
            con.executemany("""INSERT INTO salary_benchmark
                (department,role,low,average,high,note,pay_status,mapping_status,
                 internal_role,source_url,retrieved_at)
                VALUES (:department,:role,:low,:average,:high,:note,:pay_status,:mapping_status,
                        :internal_role,:source_url,:retrieved_at)
                ON CONFLICT(role) DO UPDATE SET
                department=excluded.department, low=excluded.low, average=excluded.average,
                high=excluded.high, note=excluded.note, pay_status=excluded.pay_status,
                mapping_status=excluded.mapping_status, internal_role=excluded.internal_role,
                source_url=excluded.source_url, retrieved_at=excluded.retrieved_at""",
                df.assign(retrieved_at=now.isoformat()).to_dict("records"))
            count = con.execute("SELECT COUNT(*) FROM salary_benchmark").fetchone()[0]
            if count != 9:
                raise ValueError("Unexpected table size. Changes rolled back.")
    print(df[["role", "low", "average", "high", "pay_status", "mapping_status"]].to_string(index=False))
    print("Saved 9/9 to salary_benchmark in", db)


if __name__ == "__main__":
    try:
        if not DB.is_file():
            raise FileNotFoundError(f"Expected database at {DB}. Check the module4 folder.")
        save(fetch_all())
    except (ValueError, requests.RequestException, sqlite3.Error, OSError) as error:
        raise SystemExit(f"Stopped: {error}")
