#!/usr/bin/env python3
"""
Email Auto-Replier - Fixed Version
"""

import os
import sys
import base64
import re
import json
from datetime import datetime, timedelta
from email.mime.text import MIMEText
from typing import Dict, List, Optional, Tuple

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

import config

SCOPES = [
    'https://www.googleapis.com/auth/gmail.readonly',
    'https://www.googleapis.com/auth/gmail.compose',
    'https://www.googleapis.com/auth/gmail.modify'
]

class SmartClassifier:
    """Fixed classifier with better scoring"""
    
    def __init__(self):
        pass
    
    def detect_language(self, text: str) -> str:
        """Simple language detection"""
        text_lower = text.lower()
        
        german_words = ['sehr', 'geehrte', 'bewerbung', 'stellen', 'bitte', 
                       'danke', 'mit freundlichen', 'grüßen', 'leider', 'bedauern']
        
        german_count = sum(1 for word in german_words if word in text_lower)
        
        # If it has several German words, it's German
        if german_count >= 3:
            return 'german'
        return 'english'
    
    def calculate_score(self, text: str, language: str) -> Dict:
        """Calculate rejection score with better logic"""
        text_lower = text.lower()
        score = 0
        matched_keywords = []
        negative_matches = []
        
        # Check for IGNORE patterns first
        for pattern in config.IGNORE_PATTERNS:
            if re.search(pattern, text_lower, re.IGNORECASE):
                return {
                    'score': -100,
                    'matched': ['IGNORED - Auto-reply/Out of office'],
                    'negatives': [],
                    'ignored': True
                }
        
        # Check POSITIVE rejection keywords
        if language in config.REJECTION_KEYWORDS_SCORED:
            for keyword, points in config.REJECTION_KEYWORDS_SCORED[language].items():
                if keyword in text_lower:
                    score += points
                    matched_keywords.append(f"{keyword} (+{points})")
        
        # Check NEGATIVE indicators (reduce score)
        if language in config.NEGATIVE_INDICATORS:
            for keyword, points in config.NEGATIVE_INDICATORS[language].items():
                if keyword in text_lower:
                    score += points  # points are negative
                    negative_matches.append(f"{keyword} ({points})")
        
        # Special case: If it starts with personalized greeting but has strong rejection
        if re.search(r'dear\s+[a-z]+,', text_lower, re.IGNORECASE) or \
           re.search(r'sehr geehrte', text_lower, re.IGNORECASE):
            # Personalized greeting reduces false positives
            if score < 50:  # If score isn't already high
                score -= 10
                negative_matches.append("Personalized greeting (-10)")
        
        # Special case: Contains both rejection and interview = conflicting
        has_rejection = any(kw in text_lower for kw in ['unfortunately', 'regret', 'leider', 'bedauern'])
        has_interview = any(kw in text_lower for kw in ['interview', 'vorstellungsgespräch', 'next round', 'nächste runde'])
        
        if has_rejection and has_interview:
            score = 0  # Reset - conflicting
            matched_keywords.append("CONFLICT: Has both rejection and interview mentions")
        
        # Ensure score is between 0-100
        score = max(0, min(100, score))
        
        return {
            'score': score,
            'matched': matched_keywords,
            'negatives': negative_matches,
            'ignored': False
        }
    
    def classify(self, subject: str, snippet: str, body: str = "") -> Dict:
        """Classify an email"""
        full_text = f"{subject} {snippet} {body}".lower()
        language = self.detect_language(f"{subject} {snippet}")
        
        result = self.calculate_score(full_text, language)
        
        if result['ignored']:
            return {
                'is_rejection': False,
                'confidence': 0,
                'language': language,
                'reasons': ['Auto-reply / Out of office - Ignored']
            }
        
        confidence = result['score']
        is_rejection = confidence >= config.MIN_CONFIDENCE_SCORE
        
        reasons = []
        if result['matched']:
            reasons.extend(result['matched'][:3])  # Top 3 matches
        if result['negatives']:
            reasons.extend(result['negatives'][:2])  # Top 2 negatives
        
        return {
            'is_rejection': is_rejection,
            'confidence': confidence,
            'language': language,
            'reasons': reasons,
            'score_details': result
        }

class EmailAutoReplier:
    """Main replier with fixed logic"""
    
    def __init__(self):
        self.service = None
        self.classifier = SmartClassifier()
        self.stats = {'processed': 0, 'rejections': 0, 'drafts': 0, 'skipped': 0}
    
    def authenticate(self):
        """Authenticate with Gmail"""
        print("🔐 Authenticating...")
        
        creds = None
        if os.path.exists('token.json'):
            try:
                creds = Credentials.from_authorized_user_file('token.json', SCOPES)
            except:
                os.remove('token.json')
        
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                flow = InstalledAppFlow.from_client_secrets_file('credentials.json', SCOPES)
                creds = flow.run_local_server(port=0)
            
            with open('token.json', 'w') as token:
                token.write(creds.to_json())
        
        self.service = build('gmail', 'v1', credentials=creds)
        profile = self.service.users().getProfile(userId='me').execute()
        print(f"✅ Authenticated as: {profile.get('emailAddress')}")
        return True
    
    def build_search_query(self, days: int) -> str:
        """Build search query that catches more emails"""
        date_cutoff = (datetime.now() - timedelta(days=days)).strftime('%Y/%m/%d')
        
        # Broader search terms
        rejection_terms = [
            '"unfortunately"',
            '"regret"',
            '"not moving"',
            '"not selected"',
            '"other candidate"',
            '"leider"',
            '"bedauern"',
            '"nicht ausgewählt"',
            '"position filled"',
            '"stelle besetzt"'
        ]
        
        query_parts = [
            f'after:{date_cutoff}',
            f'({" OR ".join(rejection_terms[:8])})',  # Use first 8 terms
            '-label:replied',
            '-label:sent',
            'in:inbox'
        ]
        
        return ' '.join(query_parts)
    
    def search_emails(self, days: int):
        """Search for emails"""
        query = self.build_search_query(days)
        
        if config.DEBUG_MODE:
            print(f"🔍 Search query: {query}")
        
        try:
            results = self.service.users().messages().list(
                userId='me',
                q=query,
                maxResults=config.MAX_EMAILS
            ).execute()
            
            messages = results.get('messages', [])
            print(f"📧 Found {len(messages)} potential emails")
            return messages
            
        except HttpError as e:
            print(f"❌ Search error: {e}")
            return []
    
    def get_email_details(self, msg_id: str):
        """Get email details"""
        try:
            msg = self.service.users().messages().get(
                userId='me', id=msg_id, format='full'
            ).execute()
            
            details = {
                'id': msg_id,
                'threadId': msg['threadId'],
                'snippet': msg.get('snippet', ''),
                'labels': msg.get('labelIds', [])
            }
            
            # Extract headers
            for header in msg['payload']['headers']:
                name = header['name'].lower()
                value = header['value']
                
                if name == 'from':
                    details['from'] = value
                    match = re.match(r'(?:"?([^"]*)"?\s)?(?:<?(.+@[^>]+)>?)', value)
                    if match:
                        details['sender_name'] = match.group(1) or ''
                        details['sender_email'] = match.group(2) or value
                
                elif name == 'subject':
                    details['subject'] = value
                elif name == 'date':
                    details['date'] = value
            
            # Get body if possible
            if 'parts' in msg['payload']:
                for part in msg['payload']['parts']:
                    if part['mimeType'] == 'text/plain' and 'data' in part['body']:
                        body = base64.urlsafe_b64decode(part['body']['data']).decode('utf-8', errors='ignore')
                        details['body'] = body[:500]
                        break
            
            # Extract company
            email = details.get('sender_email', '')
            if '@' in email:
                domain = email.split('@')[1]
                company = re.sub(r'\..+$', '', domain.replace('.com', '').replace('.de', ''))
                details['company'] = company.capitalize() or 'the company'
            else:
                details['company'] = 'the company'
            
            return details
            
        except Exception as e:
            print(f"❌ Error getting email: {e}")
            return None
    
    def should_process_email(self, details: Dict) -> bool:
        """Check if we should process this email"""
        # Skip if already replied
        if 'SENT' in details.get('labels', []):
            return False
        
        # Skip if from excluded domains
        email = details.get('sender_email', '').lower()
        for domain in config.EXCLUDE_DOMAINS:
            if domain in email:
                return False
        
        return True
    
    def analyze_email(self, details: Dict) -> Tuple[bool, Dict]:
        """Analyze if email is a rejection"""
        classification = self.classifier.classify(
            details.get('subject', ''),
            details.get('snippet', ''),
            details.get('body', '')
        )
        
        if config.DEBUG_MODE and classification['reasons']:
            print(f"   Score: {classification['confidence']}%")
            for reason in classification['reasons'][:2]:
                print(f"   • {reason}")
        
        return classification['is_rejection'], classification
    
    def create_reply(self, details: Dict, classification: Dict) -> str:
        """Create reply text"""
        language = classification['language']
        template_type = 'brief' if config.USE_BRIEF_TEMPLATE else 'standard'
        
        # Get sender name
        sender_name = details.get('sender_name', '')
        if sender_name:
            # Extract first name
            parts = sender_name.split()
            first_name = parts[0] if parts else sender_name
        else:
            first_name = 'Hiring Manager' if language == 'english' else 'Damen und Herren'
        
        # Get job title from subject
        subject = details.get('subject', '')
        job_match = re.search(r'(?:als|für|for|regarding|position|stelle)[:\s]*([^,(]+)', subject, re.IGNORECASE)
        if job_match:
            job_title = job_match.group(1).strip()
        else:
            job_title = 'the position' if language == 'english' else 'die Stelle'
        
        # Get company
        company = details.get('company', '')
        if not company or company == 'The Company':
            company = 'your company' if language == 'english' else 'Ihrem Unternehmen'
        
        # Get template
        if language in config.REPLY_TEMPLATES and template_type in config.REPLY_TEMPLATES[language]:
            template = config.REPLY_TEMPLATES[language][template_type]
        else:
            # Fallback
            if language == 'german':
                template = config.REPLY_TEMPLATES['german']['standard']
            else:
                template = config.REPLY_TEMPLATES['english']['standard']
        
        # Format template
        reply = template.format(
            sender_name=first_name,
            job_title=job_title,
            company=company,
            signature=config.SIGNATURE if language == 'english' else config.YOUR_NAME
        )
        
        return reply
    
    def create_draft_reply(self, details: Dict, reply_text: str) -> bool:
        """Create draft in Gmail"""
        if config.DRY_RUN:
            print("🌵 DRY RUN: Would create draft")
            return True
        
        try:
            msg = MIMEText(reply_text)
            msg['To'] = details.get('from', '')
            msg['Subject'] = f"Re: {details.get('subject', '')}"
            
            raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
            
            draft = {
                'message': {
                    'raw': raw,
                    'threadId': details.get('threadId')
                }
            }
            
            self.service.users().drafts().create(userId='me', body=draft).execute()
            return True
            
        except Exception as e:
            print(f"❌ Error creating draft: {e}")
            return False
    
    def process_single_email(self, msg: Dict, index: int, total: int) -> str:
        """Process a single email"""
        print(f"\n{'='*50}")
        print(f"📧 Email {index}/{total}")
        
        details = self.get_email_details(msg['id'])
        if not details:
            return 'error'
        
        print(f"From: {details.get('from', 'N/A')}")
        print(f"Subject: {details.get('subject', 'N/A')}")
        
        # Check if we should process
        if not self.should_process_email(details):
            print("⏭️  Skipping (already replied or excluded)")
            self.stats['skipped'] += 1
            return 'skipped'
        
        # Analyze
        is_rejection, classification = self.analyze_email(details)
        
        if not is_rejection:
            print(f"⏭️  Not a rejection ({classification['confidence']}% confidence)")
            self.stats['skipped'] += 1
            return 'not_rejection'
        
        self.stats['rejections'] += 1
        print(f"✅ Detected as rejection ({classification['confidence']}% confidence)")
        
        # Create reply
        reply = self.create_reply(details, classification)
        
        # Show preview
        print(f"\n📝 Reply preview:")
        print("-" * 40)
        lines = reply.split('\n')[:5]
        for line in lines:
            if line.strip():
                print(f"  {line}")
        if len(reply.split('\n')) > 5:
            print("  ...")
        print("-" * 40)
        
        # Ask for confirmation
        if config.CREATE_DRAFTS and not config.DRY_RUN:
            try:
                resp = input("\nCreate draft? (y/n/s=skip all): ").lower().strip()
                if resp == 's':
                    return 'skip_all'
                elif resp != 'y':
                    self.stats['skipped'] += 1
                    return 'skipped'
            except KeyboardInterrupt:
                return 'interrupt'
        
        # Create draft
        if config.CREATE_DRAFTS:
            if self.create_draft_reply(details, reply):
                print("✅ Draft created!")
                self.stats['drafts'] += 1
                return 'created'
            else:
                return 'failed'
        
        return 'preview'
    
    def run(self):
        """Main run method"""
        print("="*60)
        print("📧 EMAIL AUTO-REPLIER (FIXED VERSION)")
        print("="*60)
        
        print(f"\n⚙️  Settings:")
        print(f"  • Min confidence: {config.MIN_CONFIDENCE_SCORE}%")
        print(f"  • Dry run: {config.DRY_RUN}")
        print(f"  • Debug: {config.DEBUG_MODE}")
        
        if not self.authenticate():
            return
        
        emails = self.search_emails(config.DAYS_TO_SEARCH)
        if not emails:
            print("🎉 No emails found to process")
            return
        
        print(f"\n🔄 Processing {len(emails)} email(s)...")
        
        for i, msg in enumerate(emails, 1):
            result = self.process_single_email(msg, i, len(emails))
            
            if result == 'skip_all':
                print("⏸️  Skipping all remaining")
                break
            elif result == 'interrupt':
                print("\n🛑 Interrupted")
                break
        
        # Summary
        print(f"\n{'='*60}")
        print("📊 SUMMARY")
        print('='*60)
        print(f"Emails analyzed: {len(emails)}")
        print(f"Rejections found: {self.stats['rejections']}")
        print(f"Drafts created: {self.stats['drafts']}")
        print(f"Skipped: {self.stats['skipped']}")
        
        if config.CREATE_DRAFTS and self.stats['drafts'] > 0:
            if config.DRY_RUN:
                print("\n🌵 DRY RUN: No actual drafts created")
            else:
                print("\n✅ Check your Gmail drafts folder!")
        
        print("\n🎯 Done!")

def main():
    """Entry point"""
    try:
        replier = EmailAutoReplier()
        replier.run()
    except KeyboardInterrupt:
        print("\n\n🛑 Interrupted")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == '__main__':
    main()