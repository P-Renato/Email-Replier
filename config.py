# config.py - Fixed scoring system
import os
import re
from dotenv import load_dotenv

load_dotenv()

# ===== PERSONAL CONFIG =====
YOUR_NAME = os.getenv('YOUR_NAME', 'Renato de Bakker')
YOUR_EMAIL = os.getenv('YOUR_EMAIL', 'prmontagni.85@gmail.com')
DAYS_TO_SEARCH = 14
CREATE_DRAFTS = True

# ===== SIGNATURE =====
def get_signature():
    """Build your signature from environment variables"""
    signature = f"Best regards,\n{YOUR_NAME}"
    
    phone = os.getenv('YOUR_PHONE', '')
    linkedin = os.getenv('YOUR_LINKEDIN', '')
    
    if phone:
        signature += f"\n{phone}"
    if linkedin:
        signature += f"\n{linkedin}"
    
    return signature

SIGNATURE = get_signature()

# ===== REJECTION DETECTION SETTINGS =====
# Minimum confidence score (0-100)
MIN_CONFIDENCE_SCORE = 40  # Lowered from 60

# ===== REJECTION KEYWORDS WITH SCORES =====
# Each keyword has a base score
REJECTION_KEYWORDS_SCORED = {
    'english': {
        # Strong unambiguous rejections
        'unfortunately we have': 60,
        'regret to inform you': 60,
        'not moving forward with': 60,
        'will not be proceeding': 55,
        'have decided not to': 55,
        'not selected for': 30,
        'position has been filled': 50,
        'other candidate was': 50,
        
        # ADD THESE NEW PHRASES (40 points each - strong):
        'cancel your application': 60,
        'we have to cancel your application': 60,
        'cannot consider your application': 60,
        'no further consideration': 60,
        'cannot consider any further': 60,
        'will not be considered': 55,
        
        # Medium strength
        'not moving forward': 45,
        'cannot proceed': 45,
        'not advance': 40,
        'decided to pursue': 40,
        'does not fully match': 40,        # ADD THIS
        'does not meet our': 40,           # ADD THIS
        
        # Weaker indicators
        'other candidates': 15,
        'after careful consideration': 15,
        'many qualified': 10,
        'difficult decision': 10,
        'not successful': 10,
        'wish you all the best': 40,       # ADD THIS (common closing)
    },
    'german': {
        # Strong unambiguous
        'leider müssen wir': 40,
        'bedauern mitzuteilen, dass': 40,
        'kommen nicht weiter mit': 35,
        'nicht fortfahren können': 35,
        'nicht ausgewählt für': 30,
        'stelle bereits besetzt': 30,
        
        # Medium
        'anderen bewerber ausgewählt': 25,
        'kann nicht fortgesetzt': 25,
        'werden nicht weiterkommen': 20,
        'entschieden uns für andere': 20,
        
        # Weaker
        'nicht ausgewählt': 15,
        'anderen kandidaten': 15,
        'nach sorgfältiger prüfung': 10,
        'vielen bewerbungen': 10,
        'schwierige entscheidung': 10,
    }
}

# NEGATIVE INDICATORS (reduce score if present)
NEGATIVE_INDICATORS = {
    'english': {
        # Application confirmations (strong negative)
        'application received': -40,
        'confirming receipt': -40,
        'thank you for applying': -30,
        'received your application': -30,
        
        # Positive next steps (very strong negative)
        'congratulations': -50,
        'next round': -50,
        'next step': -45,
        'interview invitation': -50,
        'schedule an interview': -45,
        'proceed to the next': -40,
        
        # Mixed signals (mild negative)
        'thank you for your interest': -20,
        'we appreciate your': -15,
        
    },
    'german': {
        'bewerbung erhalten': -40,
        'bestätigen den eingang': -40,
        'danke für ihre bewerbung': -30,
        'ihre bewerbung erhalten': -30,
        
        'herzlichen glückwunsch': -50,
        'nächste runde': -50,
        'vorstellungsgespräch einladung': -50,
        'interview termin': -45,
        'weiter zum nächsten': -40,
        
        'danke für ihr interesse': -20,
        'wir schätzen ihr': -15,
    }
}

# PATTERNS TO IGNORE COMPLETELY
IGNORE_PATTERNS = [
    r'^automatic reply',
    r'^out of office',
    r'^abwesenheitsnotiz',
    r'^auto response',
    r'abwesenheitsbenachrichtigung',
    r'vacation response',
    r'urlaubsvertretung'
]

# ===== REPLY TEMPLATES =====
REPLY_TEMPLATES = {
    'english': {
        'standard': """Dear {sender_name},

Thank you for getting back to me regarding {job_title} at {company}. 
I appreciate you taking the time to consider my application and letting me know about your decision.

While I'm disappointed I won't be moving forward, I remain interested in opportunities at {company}. 
I was impressed by what I learned about your team during the application process.

If similar positions open up in the future, I would be grateful for consideration.

Thank you again for your time.

{signature}""",
        
        'brief': """Dear {sender_name},

Thank you for the update regarding {job_title} at {company}.

While disappointed not to proceed, I remain interested in {company} and would welcome future opportunities.

Best regards,
{signature}"""
    },
    
    'german': {
        'standard': """Sehr geehrte(r) {sender_name},

vielen Dank für Ihre Rückmeldung zur Stelle als {job_title} bei {company}.
Ich schätze es, dass Sie sich die Zeit genommen haben, meine Bewerbung zu prüfen und mich über Ihre Entscheidung zu informieren.

Obwohl es mich enttäuscht, dass ich nicht weiterkomme, bleibe ich an Möglichkeiten bei {company} interessiert.
Ich war beeindruckt von Ihrem Team während des Bewerbungsprozesses.

Sollten ähnliche Positionen frei werden, wäre ich dankbar für erneute Berücksichtigung.

Nochmals vielen Dank für Ihre Mühe.

Mit freundlichen Grüßen,
{signature}""",
        
        'brief': """Sehr geehrte(r) {sender_name},

vielen Dank für die Rückmeldung zur Stelle als {job_title} bei {company}.

Auch wenn ich enttäuscht bin, bleibe ich an {company} interessiert und wäre für zukünftige Möglichkeiten dankbar.

Mit freundlichen Grüßen,
{signature}"""
    }
}

# ===== PROCESSING SETTINGS =====
USE_BRIEF_TEMPLATE = False
FILTER_DOMAINS = []
EXCLUDE_DOMAINS = ['noreply', 'no-reply', 'donotreply', 'notifications']
MAX_EMAILS = 30
ADD_LABEL = False
LABEL_NAME = "Auto-Replied"
DRY_RUN = False  # Set to True for testing

# Debug mode - shows detailed scoring
DEBUG_MODE = True