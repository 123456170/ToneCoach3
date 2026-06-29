import re
from typing import Dict, List

def parse_email(raw_text: str) -> Dict:
    lines = [line.strip() for line in raw_text.split('\n') if line.strip()]
    
    subject = next((line for line in lines if line.lower().startswith('subject:')), 'No Subject')
    greeting = next((line for line in lines if re.match(r'^(hi|hello|dear)', line, re.I)), '')
    
    body_start = next((i for i, line in enumerate(lines) if re.match(r'^(hi|hello|dear)', line, re.I)), 0) + 1
    body_lines = lines[body_start:]
    
    sign_off = next((line for line in reversed(lines) if re.match(r'^(best|regards|thanks|sincerely)', line, re.I)), '')
    
    body = ' '.join(body_lines)
    action_requests = [line for line in body_lines if any(kw in line.lower() for kw in ['please', 'could', 'would', 'need', 'let me know'])]
    
    return {
        "subject": subject,
        "greeting": greeting,
        "body_paragraphs": body_lines,
        "body": body,
        "action_requests": action_requests,
        "sign_off": sign_off,
        "word_count": len(re.findall(r'\w+', raw_text)),
        "sentence_count": len(re.split(r'[.!?]+', body)),
        "raw": raw_text
    }