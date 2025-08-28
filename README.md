# AI Data Engineer Challenge

**Objective**: Demonstrate skills in data ingestion, KPI modeling, and API access with conversational AI

## Project Description

Complete analytics system that includes:
- Automated data ingestion orchestrated with n8n
- SQLite data warehouse with enterprise metadata tracking
- Marketing KPI calculations (CAC, ROAS) with temporal analysis
- REST API for analyst access to metrics
- Conversational AI system for natural language queries

## Technology Stack

- **Orchestration**: n8n (workflow automation)
- **Database**: SQLite (analytics warehouse)
- **Backend**: Flask (REST API)
- **AI**: Google Gemini 2.0 Flash (conversational queries)
- **Data Processing**: Python with pandas

## Setup Instructions

### Prerequisites
- Python 3.8+
- Node.js (for n8n)
- Google API key for Gemini (for conversational AI feature)

### Quick Start (Database and Results Included)
The repository includes pre-processed data and results for immediate evaluation:
- `data/warehouse.db` - SQLite database with 2,000 ingested records
- `data/kpi_results.csv` - Calculated KPI results (Part 2 requirement)
- `screenshots/` - Evidence of working system

### 1. Install Python dependencies
```bash
pip install -r requirements.txt
```

### 2. Setup environment variables (Optional)
Copy the example file and configure:
```bash
cp .env.example .env
# Edit .env with your API key if you want to test conversational AI
```

Key variables:
- `GEMINI_API_KEY` - Required only for `/chat` endpoint (conversational AI)
- `DATABASE_PATH` - Optional, defaults to `data/warehouse.db`
- `FLASK_ENV`, `FLASK_DEBUG` - Optional, for development settings

*Note: The system works without environment variables for basic API endpoints.*

### 3. Start the API server
```bash
python api/app.py
```
The API will be available at http://localhost:5000

### 4. Setup n8n (Optional - for workflow demonstration)
```bash
# Install n8n globally
npm install n8n -g

# Start n8n (opens at http://localhost:5678)
n8n start

# Import the workflow from n8n/My workflow.json
```

### 5. Re-run data processing (Optional)
If you want to see the ingestion process:
```bash
# Re-ingest data
python scripts/sqlite_ingestion.py

# Re-calculate KPIs
python scripts/run_kpi_analysis.py
```

## Project Structure

```
ai-data-engineer-challenge/
├── README.md
├── requirements.txt
├── .env
├── ads_spend.csv
├── data/
│   ├── warehouse.db
│   └── kpi_results.csv
├── scripts/
│   ├── sqlite_ingestion.py
│   └── run_kpi_analysis.py
├── sql/
│   ├── create_tables.sql
│   └── kpi_queries.sql
├── api/
│   ├── app.py
│   ├── gemini_client.py
│   └── conversational_agent.py
├── docs/
│   ├── evidence_checklist.md
│   ├── scalability_roadmap.md
│   └── screenshots/
├── n8n/
│   └── workflow.json
└── tests/
    └── test_chat_api.py
```

## Challenge Requirements Fulfilled

**Part 1 - Data Ingestion**
- n8n workflow orchestration for data pipeline
- SQLite warehouse with enterprise metadata tracking
- Data persistence validation with 2,000 records processed

**Part 2 - KPI Modeling**
- CAC calculation: spend / conversions
- ROAS calculation: (conversions × 100) / spend
- Temporal analysis: last 30 days vs prior 30 days comparison
- Results exported to compact table format

**Part 3 - Analyst Access**
- REST API implementation chosen over SQL script option
- Multiple endpoints: /health, /metrics, /chat
- JSON responses with structured data

**Part 4 - Conversational AI (Bonus)**
- Complete natural language processing system
- Gemini 2.0 Flash integration
- Professional insights generation beyond simple keyword mapping

## API Endpoints

- `GET /` - API documentation and available endpoints
- `GET /health` - System health check and record count
- `GET /metrics` - Default KPI comparison (last 30 vs prior 30 days)
- `GET /metrics?start=YYYY-MM-DD&end=YYYY-MM-DD` - Custom date range analysis
- `POST /chat` - Conversational AI for natural language queries

## KPI Calculations

**Customer Acquisition Cost (CAC)**
```
CAC = Total Spend / Total Conversions
```

**Return on Ad Spend (ROAS)**
```
ROAS = (Conversions × 100) / Total Spend
```
*Assumes $100 revenue per conversion as specified in requirements*

**Temporal Analysis**
- Compares performance between two 30-day periods
- Calculates percentage change for trend analysis
- Provides actionable insights for budget allocation

## Conversational AI System

The system implements a sophisticated natural language interface that allows users to query marketing data using conversational English.

**Current Implementation**
- Hybrid intent detection combining keyword matching with LLM processing
- Template-based SQL query execution for consistent results
- Gemini 2.0 Flash for natural language response generation
- Support for CAC, ROAS, and platform comparison queries
- 100% success rate on core use cases

**Example Queries**
- "What is Meta's CAC performance?"
- "Which platform should I invest more in?"
- "Compare Google vs Meta ROAS"

## Technical Architecture

**Database Layer**
- SQLite for development and demonstration
- Designed for easy migration to PostgreSQL for production
- Enterprise metadata tracking (load_date, source_file_name, batch_id)

**API Layer**
- Flask framework with modular endpoint design
- Proper error handling and input validation
- Structured JSON responses for easy integration

**AI Layer**
- Gemini 2.0 Flash for cost-effective natural language processing
- Template-based approach prioritizes reliability over flexibility
- Modular design allows for future enhancement

**Orchestration Layer**
- n8n for visual workflow management
- Suitable for non-technical stakeholder understanding
- Scalable for complex data pipeline requirements

## Scalability Considerations

The current architecture supports future enhancements including:
- Dynamic SQL generation for flexible querying
- Extended metrics (CTR, CPC, Conversion Rate, CPM)
- Multi-dimensional analysis (country, device, campaign, account)
- Advanced analytics (cohort analysis, trend forecasting)
- Real-time data streaming capabilities

## Usage Examples

**Health Check**
```bash
curl http://localhost:5000/health
```

**Get KPI Metrics**
```bash
curl http://localhost:5000/metrics
```

**Conversational Query**
```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{"question": "What is Meta CAC performance?"}'
```

## For Evaluators

### Quick Evaluation Guide
1. **Part 1 - Ingestion**: Check `data/warehouse.db` (2,000 records with metadata)
2. **Part 2 - KPI Modeling**: View `data/kpi_results.csv` (CAC/ROAS with temporal analysis)
3. **Part 3 - API Access**: Test endpoints at http://localhost:5000
4. **Part 4 - Conversational AI**: Try `/chat` endpoint with natural language questions

### Evidence Provided
- **Screenshots**: `screenshots/` folder with system demonstrations
- **N8N Workflow**: `n8n/My workflow.json` for import
- **Working Database**: Pre-loaded with processed data
- **KPI Results**: Calculated metrics ready for review

### System Highlights
- Production-ready architecture with proper error handling
- Conversational AI exceeding basic requirements
- Complete temporal analysis with business insights
- Scalable design documented in `docs/scalability_roadmap.md`

---

**Author**: Angel


