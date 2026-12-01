import re
from typing import List, Dict, Optional, Tuple

class ContactFinder:
    EMAIL_REGEX = re.compile(r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+')
    # Phone number regex supporting international, Trinidad (+1 868), and standard formats
    PHONE_REGEX = re.compile(r'(?:\+?1[-.\s]?)?\(?(?:868|[2-9]\d{2})\)?[-.\s]?\d{3}[-.\s]?\d{4}')
    
    LINKEDIN_REGEX = re.compile(r'https?://(?:[a-z]{2,3}\.)?linkedin\.com/in/[a-zA-Z0-9-_%]+', re.IGNORECASE)
    TWITTER_REGEX = re.compile(r'https?://(?:www\.)?(?:twitter|x)\.com/[a-zA-Z0-9_]+', re.IGNORECASE)
    FACEBOOK_REGEX = re.compile(r'https?://(?:www\.)?facebook\.com/[a-zA-Z0-9_.-]+', re.IGNORECASE)

    IGNORED_EMAIL_DOMAINS = {"example.com", "domain.com", "wixpress.com", "sentry.io", "w3.org", "schema.org"}
    IGNORED_EMAIL_PREFIXES = {"noreply", "no-reply", "mailer-daemon", "privacy", "unsubscribe"}

    @classmethod
    def extract_emails_from_text(cls, text: str, domain_filter: Optional[str] = None) -> List[str]:
        if not text:
            return []
        raw_emails = cls.EMAIL_REGEX.findall(text)
        cleaned = set()
        for email in raw_emails:
            email_clean = email.lower().strip(".,;:()[]{}<>\"'")
            parts = email_clean.split("@")
            if len(parts) != 2:
                continue
            user, host = parts
            if host in cls.IGNORED_EMAIL_DOMAINS:
                continue
            if user in cls.IGNORED_EMAIL_PREFIXES:
                continue
            if domain_filter and not host.endswith(domain_filter.lower()):
                continue
            cleaned.add(email_clean)
        return sorted(list(cleaned))

    @classmethod
    def extract_phones_from_text(cls, text: str) -> List[str]:
        if not text:
            return []
        raw_phones = cls.PHONE_REGEX.findall(text)
        cleaned = set()
        for phone in raw_phones:
            phone_clean = phone.strip(".,;:()[]{}<>\"'")
            if len(re.sub(r'\D', '', phone_clean)) >= 7:
                cleaned.add(phone_clean)
        return sorted(list(cleaned))

    @classmethod
    def extract_socials_from_text(cls, text: str) -> Dict[str, str]:
        socials = {}
        if not text:
            return socials
            
        li_matches = cls.LINKEDIN_REGEX.findall(text)
        if li_matches:
            socials["linkedin"] = li_matches[0]
            
        tw_matches = cls.TWITTER_REGEX.findall(text)
        if tw_matches:
            socials["twitter"] = tw_matches[0]

        fb_matches = cls.FACEBOOK_REGEX.findall(text)
        if fb_matches:
            socials["facebook"] = fb_matches[0]
            
        return socials

    @classmethod
    def generate_candidate_emails(cls, full_name: str, domain: str) -> List[str]:
        """
        Generates probable standard corporate email patterns:
        - first.last@domain
        - first@domain
        - flast@domain
        - firstl@domain
        """
        if not full_name or not domain:
            return []
            
        parts = re.sub(r'[^a-zA-Z\s]', '', full_name).lower().split()
        if not parts:
            return []
            
        first = parts[0]
        last = parts[-1] if len(parts) > 1 else ""
        
        # Clean domain
        clean_domain = domain.replace("https://", "").replace("http://", "").split("/")[0]
        if clean_domain.startswith("www."):
            clean_domain = clean_domain[4:]
            
        candidates = []
        if first and last:
            candidates.append(f"{first}.{last}@{clean_domain}")
            candidates.append(f"{first[0]}{last}@{clean_domain}")
            candidates.append(f"{first}@{clean_domain}")
            candidates.append(f"{first}{last[0]}@{clean_domain}")
        elif first:
            candidates.append(f"{first}@{clean_domain}")
            
        return candidates
