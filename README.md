# Event & Registration Manager

A full-stack web application built with **Python**, **Streamlit**, and **MongoDB Atlas** to manage college events, student registrations, attendance tracking, and CSV roster exports.

## Features
- **Live Dashboard:** Real-time KPI metrics for total events, registrations, and attendance rate.
- **Event Management:** Create events with auto-generated IDs and track capacity with visual progress bars.
- **Smart Registration:** Prevents overbooking and blocks duplicate student roll numbers.
- **Attendance & Export:** Mark students present, unregister participants, and download rosters as `.csv`.

## Tech Stack
- **Frontend:** Streamlit
- **Backend:** Python (`pymongo`)
- **Database:** MongoDB Atlas (NoSQL)

## Run Locally
1. Install dependencies:
   ```bash
   pip install -r requirements.txt