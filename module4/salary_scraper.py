"""KL salary page check. Run once for Sales Executive, or use --all.
Local inspection only. Does not store HTML or write to hr_project.db.
"""
import argparse
import re
import time
from urllib.robotparser import RobotFileParser

import pandas as pd
import requests
from bs4 import BeautifulSoup

BASE = "https://www.ajobthing.com"
AGENT = "BAPSalaryCheck"
JOBS = {
    "Sales": ["Sales Executive", "Sales Representative", "Sales Manager"],
    "Human Resources": ["Human Resource Executive", "HR Manager", "Recruiter"],
    "Technology": ["Software Engineer", "Data Scientist", "Machine Learning Engineer"],
}


def salary_url(role):
    slug = role.lower().replace(" ", "-")
    return BASE + "/resources/recruitment-tools/salary-comparison-tool/" + slug + "-salary-in-kuala-lumpur"


def parse_salary(html, role):
    # BeautifulSoup reads the HTML. Flatten spaces between separate tags.
    soup = BeautifulSoup(html, "html.parser")
    text = " ".join(" ".join(soup.stripped_strings).split())

    # Match the summary for this exact job and city, avoiding job ads below it.
    money = r"RM\s*([0-9][0-9,]*)"
    pattern = (money + r"\s*[-–—]\s*" + money + r"\s*/\s*Month\s+"
               r"The average total monthly income for " + re.escape(role)
               + r" in Kuala Lumpur is " + money)
    hits = re.findall(pattern, text, flags=re.I)
    if len(hits) != 1:
        raise ValueError("Expected one matching KL monthly summary. Check the page layout.")
    low, high, avg = [int(x.replace(",", "")) for x in hits[0]]
    if not 0 < low <= avg <= high:
        raise ValueError("Invalid salary order or non-positive amount")

    notes = []
    if avg in (low, high):
        notes.append("average at boundary")
    for p in soup.find_all("p"):
        if role.lower() not in p.get_text(" ", strip=True).lower() or len(p.text) < 100:
            continue
        amounts = [int(x.replace(",", "")) for x in re.findall(money, p.get_text(" ", strip=True))]
        if len(amounts) >= 2 and set(amounts) - {low, avg, high}:
            notes.append("check other amounts in text")
            break
    if role == "Sales Manager":
        notes.append("confirm internal Manager mapping")
    return low, avg, high, "; ".join(notes) or "parsed"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--all", action="store_true", help="Check all nine public pages")
    args = parser.parse_args()
    jobs = [(dept, role) for dept, names in JOBS.items() for role in names]
    if not args.all:
        jobs = jobs[:1]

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
            print(role, "HTTP", response.status_code, flush=True)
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

    # Pandas assembles the preview in memory only.
    df = pd.DataFrame(rows, columns=["Department", "Role", "Low", "Average", "High", "Check"])
    print(f"KL | RM/month | parsed {len(df)}/{len(jobs)}")
    if not df.empty:
        print(df.to_string(index=False))


if __name__ == "__main__":
    try:
        main()
    except (requests.RequestException, ValueError) as error:
        raise SystemExit(f"Stopped: {error}")
