# skylark-bi-agent
# 📊 Skylark BI Agent

An AI-powered Business Intelligence Agent for **Skylark Drones** that connects directly to live **Monday.com** business data and provides quick insights through an interactive Streamlit dashboard.

## 🚀 Live Application

🔗 **Live Demo:**  
https://YOUR-STREAMLIT-APP-URL.streamlit.app/

> Replace the URL above with your actual Streamlit Community Cloud URL.

---

## 📌 Project Overview

The Skylark BI Agent is designed to provide a simple interface for accessing and analyzing business data stored in Monday.com.

The application connects to two Monday.com boards:

- 🛠️ **Work Orders**
- 💼 **Deals**

The agent retrieves live data from Monday.com and provides business-level information through an interactive dashboard and conversational question interface.

---

## ✨ Features

### 📊 Business Overview

The dashboard displays:

- Total Work Orders
- Total Deals
- Total Records
- Connected Monday.com boards

### 💬 Ask the Skylark BI Agent

Users can ask natural-language business questions such as:

- How many work orders do we currently have?
- How many deals are there?
- How many total records do we have?
- How many work orders are available?
- What is the current deals pipeline?

The agent analyzes the available Monday.com data and returns an appropriate response.

### 🔄 Live Monday.com Data

The application retrieves data directly from Monday.com using the Monday.com GraphQL API.

Users can use:

**Connect / Refresh Monday.com Data**

to retrieve the latest business information.

---

## 🏗️ System Architecture

```text
                ┌─────────────────────┐
                │     Monday.com      │
                │                     │
                │  Work Orders Board  │
                │  Deals Board        │
                └──────────┬──────────┘
                           │
                           │ GraphQL API
                           ▼
                ┌─────────────────────┐
                │  Monday Client      │
                │  monday_client.py   │
                └──────────┬──────────┘
                           │
                           ▼
                ┌─────────────────────┐
                │    Streamlit App    │
                │       app.py        │
                └──────────┬──────────┘
                           │
                           ▼
                ┌─────────────────────┐
                │ Skylark BI Agent    │
                │                     │
                │ Business Overview   │
                │ Q&A Interface       │
                └─────────────────────┘
Data Flow
Monday.com
    ↓
GraphQL API
    ↓
Python API Client
    ↓
Business Data Processing
    ↓
Streamlit Dashboard
    ↓
User Questions & Business Insights
🛠️ Technologies Used
Technology	Purpose
Python	Application development
Streamlit	Interactive web application
Monday.com API	Live business data
GraphQL	API communication
Requests	HTTP/API requests
python-dotenv	Environment variable management
Pandas	Data processing
Git	Version control
GitHub	Source code repository
Streamlit Community Cloud	Application deployment
📂 Project Structure
skylark-bi-agent/
│
├── app.py
├── monday_client.py
├── requirements.txt
├── .gitignore
└── README.md
File Description

app.py

Contains the main Streamlit application, dashboard interface, business metrics, and question-answering functionality.

monday_client.py

Handles communication with the Monday.com GraphQL API and retrieves data from the Work Orders and Deals boards.

requirements.txt

Contains the Python packages required to run the application.

.gitignore

Prevents sensitive and unnecessary files such as .env from being committed to GitHub.

README.md

Contains the project documentation and setup instructions.

⚙️ Local Installation
1. Clone the repository
git clone https://github.com/sudharshan-del/skylark-bi-agent.git
2. Navigate to the project directory
cd skylark-bi-agent
3. Install dependencies
python -m pip install -r requirements.txt
4. Configure the Monday.com API token

Create a .env file in the project root:

MONDAY_API_TOKEN=your_monday_api_token
5. Run the application
python -m streamlit run app.py

The application will be available at:

http://localhost:8501
🔐 Environment Variables

The application requires a Monday.com API token to access the business data.

Required variable
MONDAY_API_TOKEN=your_monday_api_token

For local development, the token is stored in the .env file.

For Streamlit Community Cloud, the token should be configured using Streamlit Secrets.

Example:

MONDAY_API_TOKEN = "your_monday_api_token"
⚠️ Security

Never commit your actual API token to GitHub.

The .env file should remain excluded through .gitignore.

💬 Example Questions

The Skylark BI Agent can answer questions such as:

How many work orders do we currently have?
How many deals do we currently have?
How many total records do we have?
How many work orders are available?
How many deals are in the pipeline?

The answers are generated using the live data retrieved from Monday.com.

☁️ Deployment

The application is deployed using Streamlit Community Cloud.

Deployment Process
Push the project to GitHub.
Connect the GitHub repository to Streamlit Community Cloud.
Select app.py as the application entry point.
Configure the MONDAY_API_TOKEN under Streamlit Secrets.
Deploy the application.
Access the application using the generated Streamlit URL.
Live Application

🔗 Streamlit App:
https://YOUR-STREAMLIT-URL.streamlit.app/

🔒 Security

The project follows basic security practices for API credentials.

API tokens are stored using environment variables.
.env is excluded from Git tracking.
API credentials are not included in the source code.
Streamlit Secrets are used for deployed applications.
Sensitive credentials should never be shared publicly.
🚀 Future Enhancements

The following features can be added in future versions:

📈 Advanced business analytics
💰 Revenue analysis
📊 Interactive charts and visualizations
📅 Time-based business trends
🔎 Advanced data filtering
🤖 More advanced natural-language queries
📑 Automated business reports
🚨 Business alerts and notifications
📉 Sales pipeline analysis
📋 Detailed Work Order analytics
👨‍💻 Author

Sudharshan Reddy
