# Effort Intelligence Sandbox - Quick Start Guide

**Transform digital signals into economically meaningful effort**

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![Flask](https://img.shields.io/badge/flask-3.0-green.svg)](https://flask.palletsprojects.com/)
[![License](https://img.shields.io/badge/license-Proprietary-red.svg)](LICENSE)

---

## 🎯 What is This?

**Effort Intelligence (EI)** reconstructs your team's actual workday by analyzing digital signals from 11 integrated systems. Unlike timesheets (memory) or PM tools (intent), EI captures **truth** - what actually happened.

**This sandbox** is a fully functional prototype demonstrating:
- ✅ Multi-system signal ingestion (Slack, GitHub, Calendar, etc.)
- ✅ WorkBlock reconstruction (20-120 min focused work segments)
- ✅ Project/client inference with confidence scoring
- ✅ Interactive timeline visualization
- ✅ Human-in-the-loop editing
- ✅ Real-time analytics dashboard

---

## 🚀 Quick Start (2 Minutes)

### 1. Clone & Install
```bash
git clone <your-repo-url>
cd ei_sandbox
pip install -r requirements.txt
```

### 2. Run
```bash
python web_demo.py
```

### 3. Open Browser
```
http://localhost:5000
```

### 4. Try It
1. Click **"Run EI Pipeline"**
2. Click any persona card
3. Explore the interactive timeline
4. Try filters, date navigation, zoom

**That's it!** 🎉

---

## 📊 What You'll See

### Dashboard
- **15 Personas** with real work patterns
- **23,761 digital signals** across 11 systems
- **Real-time reconstruction** of their workday

### Interactive Timeline
- **Color-coded WorkBlocks** by work type
- **Smart tooltips** with project, revenue, confidence
- **Date navigation** (prev/next/picker)
- **Filters** (work type, confidence, project)
- **Zoom controls** (0.5x - 2x)
- **Summary metrics** (work time, billable %, revenue, deep work)

### Analytics
- **Billable vs Non-Billable** breakdown
- **Deep Work vs Fragmented** analysis
- **Context switches** tracking
- **Project profitability** insights

---

## 🏗️ Architecture

```
Raw Signals (11 systems)
    ↓
Normalization (parsers.py)
    ↓
ActivityEvents (models.py)
    ↓
WorkBlock Reconstruction (workblock_engine.py)
    ↓
Project/Client Inference (inference_engine.py)
    ↓
DayReconstruction (models.py)
    ↓
Web Dashboard (web_demo.py + timeline.js)
```

---

## 📁 Project Structure

```
ei_sandbox/
├── models.py              # Core data models (CDM)
├── parsers.py             # System-specific parsers
├── workblock_engine.py    # WorkBlock reconstruction
├── inference_engine.py    # Project/client inference
├── ei_pipeline.py         # Main pipeline orchestrator
├── web_demo.py            # Flask web application
├── dataset_by_system/     # Sample data (11 systems)
├── static/                # CSS, JS, timeline visualization
├── templates/             # HTML templates
└── requirements.txt       # Python dependencies
```

---

## 🔧 Key Features

### 1. Multi-System Integration
- **Slack**: Messages, threads, reactions
- **GitHub**: Commits, PRs, code reviews
- **Google Calendar**: Meetings, focus time
- **ClickUp**: Task updates, status changes
- **Figma**: Design work, iterations
- **HubSpot**: CRM updates, client interactions
- **Google Docs**: Document edits
- **Notion**: Knowledge management
- **Excel**: Financial modeling
- **Xero**: Accounting, invoicing
- **GitLab**: Merge requests, code review

### 2. Intelligent Reconstruction
- **WorkBlock Detection**: Groups events into 20-120 min segments
- **Deep Work Identification**: Detects focused work periods
- **Fragmentation Detection**: Identifies interrupted work
- **Context Switch Tracking**: Counts system/project switches

### 3. Economic Classification
- **Billable Client Work**: Revenue-generating activities
- **Non-Billable Client**: Client work not billed
- **Internal Operations**: Admin, meetings, coordination
- **Rework**: Fixing previous work
- **Learning**: Skill development
- **Coordination Overhead**: Meetings, communication

### 4. Confidence Scoring
- **High (≥70%)**: Strong project/client signals
- **Medium (40-70%)**: Moderate confidence
- **Low (<40%)**: Requires human review

### 5. Human-in-the-Loop
- **Edit WorkBlocks**: Adjust time, project, work type
- **Review Low Confidence**: Validate uncertain inferences
- **Submit for Review**: Queue changes for approval
- **Learning System**: Improves over time

---

## 🎨 Timeline Visualization Features

### Navigation
- **Date Picker**: Jump to any date
- **Prev/Next Buttons**: Navigate days
- **Today Button**: Return to current date

### Filtering
- **Work Type**: Billable, Internal, Rework, etc.
- **Confidence Level**: High, Medium, Low
- **Project**: Filter by specific project

### Interaction
- **Hover**: Rich tooltips with details
- **Click**: Expand WorkBlock details
- **Zoom**: Scale timeline (0.5x - 2x)
- **Keyboard**: Arrow keys, F (filters), Tab, Enter

### Visual Indicators
- **Color Coding**: Work type classification
- **Confidence Badges**: Visual confidence levels
- **Deep Work**: Enhanced saturation, thick borders
- **Fragmented**: Dashed borders, reduced saturation
- **Time Gaps**: Visualized breaks between work

---

## 📈 Sample Data

The sandbox includes realistic synthetic data for **January 6–31, 2025**:

### Personas
1. **Alice Chen** - Senior Developer
   - 8.5 hours work time
   - 82% billable
   - $1,360 revenue
   - 3 deep work blocks

2. **Bob Martinez** - Product Designer
   - 7.2 hours work time
   - 71% billable
   - $910 revenue
   - 2 deep work blocks

3. **Sarah Johnson** - Project Manager
   - 6.8 hours work time
   - 45% billable (high coordination)
   - $540 revenue
   - 1 deep work block

### Data Distribution
- **325 Slack messages** (21.7%)
- **195 Google Docs edits** (13.0%)
- **175 ClickUp updates** (11.7%)
- **145 Calendar events** (9.7%)
- **95 GitHub commits** (6.3%)
- **+6 more systems** (37.6%)

---

## 🚀 Deployment

### Quick Deploy (Railway - Free)
```bash
npm install -g @railway/cli
railway login
railway init
railway up
```

### Other Options
- **Render.com**: Free tier, auto-deploy
- **Heroku**: $7/month, easy setup
- **DigitalOcean**: $5/month, full control
- **AWS Lightsail**: $5/month, scalable

See **[DEPLOYMENT.md](DEPLOYMENT.md)** for detailed instructions.

---

## 🧪 Development

### Run Tests
```bash
pytest
```

### Code Quality
```bash
# Format code
black .

# Lint
flake8 .
pylint *.py

# Type check
mypy .
```

### Local Development
```bash
# Install dev dependencies
pip install -r requirements.txt

# Run with auto-reload
python web_demo.py
# or
flask --app web_demo run --debug
```

---

## 📚 Documentation

- **[README.md](README.md)** - Full documentation
- **[DEPLOYMENT.md](DEPLOYMENT.md)** - Deployment guide
- **[TIMELINE_VISUALIZATION_SPEC.md](TIMELINE_VISUALIZATION_SPEC.md)** - Timeline feature spec
- **[API_SCHEMA_2025_UPDATES.md](API_SCHEMA_2025_UPDATES.md)** - 2025 API schemas
- **[2025_API_UPDATE_SUMMARY.md](2025_API_UPDATE_SUMMARY.md)** - Update summary

---

## 🔒 Security

- ✅ No actual user data (synthetic dataset only)
- ✅ No API keys required for demo
- ✅ Privacy-first design (metadata only, no content)
- ✅ HTTPS recommended for production
- ✅ Environment variables for secrets

---

## 🎯 Use Cases

### For Professional Services Firms
- **Real Profitability**: Accurate project margins
- **True Utilization**: Actual capacity vs logged fiction
- **Hidden Work Discovery**: Coordination overhead, rework
- **Early Drift Detection**: Projects going off track
- **Burnout Prevention**: Fragmentation and overload tracking

### For Teams
- **Productivity Insights**: Deep work vs fragmentation
- **Context Switch Awareness**: Identify interruption patterns
- **Meeting Load Analysis**: Optimize synchronous time
- **Work Pattern Recognition**: Understand team rhythms

### For Individuals
- **Time Awareness**: See where time actually goes
- **Focus Optimization**: Maximize deep work periods
- **Client Balance**: Ensure fair time allocation
- **Career Development**: Track learning time

---

## 🛠️ Technology Stack

- **Backend**: Python 3.11, Flask 3.0
- **Frontend**: Vanilla JavaScript, Lucide Icons
- **Styling**: Custom CSS, responsive design
- **Data**: JSON (prototype), PostgreSQL (production)
- **Deployment**: Gunicorn, Railway/Render/Heroku
- **Testing**: Pytest
- **Code Quality**: Black, Flake8, MyPy

---

## 📊 Performance

- **Load Time**: <500ms for typical day
- **Render Time**: <200ms for 20 WorkBlocks
- **Animation**: 60fps (GPU accelerated)
- **Memory**: <10MB additional
- **API Response**: <100ms average

---

## 🔮 Roadmap

### Phase 1 (Current - Prototype)
- ✅ Core pipeline implementation
- ✅ 11-system integration
- ✅ Interactive timeline
- ✅ Human-in-the-loop editing
- ✅ 2025 API compliance

### Phase 2 (Production)
- [ ] Real API connectors
- [ ] PostgreSQL database
- [ ] User authentication
- [ ] Multi-tenant support
- [ ] Real-time webhooks

### Phase 3 (Advanced)
- [ ] AI-powered insights
- [ ] Predictive analytics
- [ ] Team comparison
- [ ] Custom reporting
- [ ] Mobile app

---

## 🤝 Contributing

This is a proprietary prototype. For production deployment or customization, contact Alethi.

---

## 📝 License

Proprietary - © 2025 Alethi. All rights reserved.

---

## 🆘 Support

**Issues?**
- Check logs: `python web_demo.py` output
- Verify Python 3.11+: `python --version`
- Check dependencies: `pip list`
- Review browser console (F12)

**Questions?**
- Read full [README.md](README.md)
- Check [DEPLOYMENT.md](DEPLOYMENT.md)
- Review code comments

---

## ✨ Quick Tips

1. **First Time?** Just click "Run EI Pipeline" and explore
2. **Want to Edit?** Click any WorkBlock, modify, submit for review
3. **Confused?** Hover over anything for tooltips
4. **Mobile?** Fully responsive, try it on your phone
5. **Deploying?** Railway is fastest (5 minutes)

---

**Built with ❤️ by Alethi**

*Transforming digital signals into economically meaningful effort*
