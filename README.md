# HR Analytics Dashboard

**Universiti Utara Malaysia · SQITK3073 Business Analytics Programming · Group 4 · A261**

This dashboard helps HR explore employee attrition and decide how to use a limited retention budget. It combines 1,470 employee records with labour market data, economic indicators and salary benchmarks for Kuala Lumpur.

## 🌐 Live dashboard

**[Open the HR Analytics Dashboard](https://hr-analytics-dashboard-production.up.railway.app/)**

No login or Python installation is required. We plan to keep the demo online through **22 January 2027**, subject to Railway’s free usage limits. If the link is unavailable, you can run the dashboard locally using the instructions below.

## 📊 Explore the dashboard

The **Overview** page shows the total number of employees, recorded departures and overall attrition rate. Use the navigation bar to open a module or switch between light and dark modes.

| Module | What you can do |
| --- | --- |
| 1. Employee Attrition Analysis | Compare attrition by department, overtime, years of service and salary group. View how recorded departures are distributed across business travel categories. |
| 2. Attrition Risk Prediction | Review the logistic regression results, explore risk groups and see the 15 active test employees with the highest predicted risks. |
| 3. Retention Budget Optimisation | Adjust the budget from RM1,000 to RM30,000. Compare the recommended actions with a strategy that supports the highest-risk employees first. |
| 4. Labour Market Intelligence | Explore Malaysian labour market trends, GDP growth, inflation and salary benchmarks. Compare attrition across roles and relative salary groups. |

## 💻 Run the dashboard locally

The project includes a SQLite database with the data used in the report. You can run the dashboard without downloading fresh data or using API keys.

1. Download and extract the project. In PyCharm, open the folder that contains `app.py`, `requirements.txt` and `hr_project.db`.
2. Open the PyCharm Terminal. Use a Python virtual environment for this project. Python 3.12 is recommended.
3. Install the packages and start the dashboard.

```bash
python -m pip install -r requirements.txt
python app.py
```

Open [http://127.0.0.1:8050](http://127.0.0.1:8050) in your browser. If the terminal shows a different address, use that address.

Keep the terminal open while using the dashboard. Press **Ctrl+C** to stop the server.

For later visits, run `python app.py` in the same environment. Always start with `app.py`. It loads the individual pages automatically.

## 🔎 Check the report results

Run these optional commands from the same project folder, one at a time.

| Command | What to check |
| --- | --- |
| `python data/employee_data_cleaning.py` | Check 1,470 cleaned records and 24 columns against the employee table. |
| `python module2/model_module2.py` | Review the performance measures and confusion matrix for 294 test employees. |
| `python module3/module3_output.py 5000` | Check which seven employees receive support under the RM5,000 budget. |
| `python module4/integration_verification.py` | Check the external data counts, overlapping years and salary matches. |

If the **Overview** shows 237 departures and an attrition rate of 16.12%, the headline figures match the report.

## Interpret the results

- **Risk scores.** The model identified 7 of 47 recorded departures at the 50% cutoff. HR should consider employee feedback and workload alongside the scores. The watchlist uses a separate 60% threshold to highlight high risk.
- **Retention budget.** The costs and effects of overtime support and career coaching are project assumptions. The estimated benefit of 0.792 avoided departures at RM5,000 is a model estimate. Actual outcomes were not measured.
- **Salary comparisons.** The employee dataset does not specify the salary currency or pay period. The dashboard uses Kuala Lumpur benchmarks for context and avoids calculating direct pay gaps.

## 📚 Data sources

| Source | Data used in the report |
| --- | --- |
| [Kaggle – HR Analytics Employee Attrition and Performance](https://www.kaggle.com/datasets/mahmoudemadabdallah/hr-analytics-employee-attrition-and-performance) | Employee records |
| [OpenDOSM](https://open.dosm.gov.my/data-catalogue/lfs_month) | Monthly labour force statistics from January 2010 to October 2026 |
| World Bank – [GDP growth](https://data.worldbank.org/indicator/NY.GDP.MKTP.KD.ZG?locations=MY) and [inflation](https://data.worldbank.org/indicator/FP.CPI.TOTL.ZG?locations=MY) | Annual Malaysian indicators from 2010 to 2025 |
| [AJobThing](https://www.ajobthing.com/resources/recruitment-tools/salary-comparison-tool) | Monthly salary benchmarks for nine roles in Kuala Lumpur |

## 📁 Project files

| File or folder | Purpose |
| --- | --- |
| `app.py` | Starts the Dash application and loads the navigation bar |
| `pages/` | Contains the Overview page and four dashboard modules |
| `assets/` | Stores stylesheets and images |
| `data/` | Contains the original and cleaned employee data and the cleaning script |
| `module1/` | Generates descriptive charts |
| `module2/` | Trains and evaluates the logistic regression model |
| `module3/` | Prints the budget allocation results using the model in `pages/module3.py` |
| `module4/` | Contains external data scripts, saved API responses, charts and verification tools |
| `hr_project.db` | Stores the four SQLite tables used by the dashboard |
| `requirements.txt` | Lists the Python packages to install |

## Updating external data

To reproduce the report, keep the supplied database. Running `module4/opendosm_api.py`, `module4/worldbank_api.py` or `module4/salary_storage.py` may change the stored values. Back up `hr_project.db` and `module4/raw_data/` before refreshing the data. The API scripts require internet access. Restart the dashboard after an update.

## 🛠️ Troubleshooting

- **Missing Python package** — Run the installation command again in the same Python environment used for `app.py`.
- **Database error** — Check that the original `hr_project.db` is next to `app.py`. An empty database will not contain the required tables.
- **Dash PageError** — Start `app.py` from the project folder. Files inside `pages/` depend on the main application.

This project was developed for coursework. Use the predictions for classroom discussion only.
