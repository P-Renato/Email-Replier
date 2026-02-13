# 📧 Email Auto-Replier

## 🎯 What This Does
A smart Python script that finds job rejection emails in your Gmail and creates polite draft replies for you to review and send.

## 🔧 How It Works
1. **Connects** to your Gmail via Google API
2. **Searches** for emails with rejection keywords (English & German)
3. **Analyzes** each email with a scoring system to avoid false positives
4. **Creates** personalized draft replies (not sent automatically)
5. **Saves** drafts to your Gmail for manual review

## 🚀 Quick Commands

### From Project Directory:
```bash
# Activate environment and run
source venv/bin/activate
python email_replier.py

# Preview mode (no drafts created)
python email_replier.py --dry-run

# Check only yesterday's emails
python email_replier.py --days 1
