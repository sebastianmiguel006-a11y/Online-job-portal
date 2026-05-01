import pdfplumber
import re
from typing import Dict, List, Optional
import logging

logger = logging.getLogger(__name__)

try:
    import fitz  # PyMuPDF
    HAS_FITZ = True
except ImportError:
    HAS_FITZ = False
    logger.warning("PyMuPDF not available, using pdfplumber only")

class PDFParser:
    """Service for parsing PDF resumes and extracting structured data."""

    def __init__(self):
        self.max_file_size = 10 * 1024 * 1024  # 10MB limit

class PDFParser:
    """Service for parsing PDF resumes and extracting structured data."""

    def __init__(self):
        self.max_file_size = 10 * 1024 * 1024  # 10MB limit

    def extract_text_from_pdf(self, file_path: str) -> str:
        """
        Extract text from PDF file using available methods.

        Args:
            file_path: Path to the PDF file

        Returns:
            Extracted text content
        """
        try:
            # Try PyMuPDF first if available
            if HAS_FITZ:
                with fitz.open(file_path) as doc:
                    text = ""
                    for page in doc:
                        text += page.get_text() + "\n"
                    
                    # If PyMuPDF extraction is poor, try pdfplumber as backup
                    if len(text.strip()) < 100:
                        text = self._extract_with_pdfplumber(file_path)
            else:
                # Use pdfplumber as primary method
                text = self._extract_with_pdfplumber(file_path)
            
            return text.strip()

        except Exception as e:
            logger.error(f"Error extracting text with primary method: {e}")
            # Fallback to pdfplumber if not already used
            if HAS_FITZ:
                try:
                    return self._extract_with_pdfplumber(file_path)
                except Exception as e2:
                    logger.error(f"Error extracting text with pdfplumber: {e2}")
                    raise Exception("Failed to extract text from PDF")
            else:
                raise Exception("Failed to extract text from PDF")

    def _extract_with_pdfplumber(self, file_path: str) -> str:
        """Extract text using pdfplumber as backup method."""
        with pdfplumber.open(file_path) as pdf:
            text = ""
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
            return text.strip()

    def parse_resume_data(self, text: str) -> Dict:
        """
        Parse resume text and extract structured data.

        Args:
            text: Raw resume text

        Returns:
            Dictionary with parsed resume data
        """
        parsed_data = {
            'personal_info': self._extract_personal_info(text),
            'skills': self._extract_skills(text),
            'experience': self._extract_experience(text),
            'education': self._extract_education(text),
            'certifications': self._extract_certifications(text),
            'projects': self._extract_projects(text),
            'languages': self._extract_languages(text),
            'raw_text': text
        }

        return parsed_data

    def validate_official_template_text(self, text: str) -> (bool, str):
        """Validate that the text comes from the official resume template."""
        if not text or len(text.strip()) < 120:
            return False, "Uploaded resume text is too short or unreadable."

        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b'
        phone_pattern = r'(\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}'
        linkedin_pattern = r'linkedin\.com/(?:in|pub)/[^\s]+'

        if not re.search(email_pattern, text):
            return False, 'Missing email address in the resume.'
        if not re.search(phone_pattern, text):
            return False, 'Missing phone number in the resume.'
        if not re.search(linkedin_pattern, text, flags=re.IGNORECASE):
            return False, 'Missing LinkedIn / Portfolio link in the resume.'

        headings = [
            'Professional Summary',
            'Work Experience',
            'Education',
            'Skills',
            'Projects',
            'Certifications'
        ]

        positions = []
        for heading in headings:
            match = re.search(r'^' + re.escape(heading) + r'\s*$', text, flags=re.MULTILINE | re.IGNORECASE)
            if not match:
                return False, f'Missing required section: {heading}.'
            positions.append(match.start())

        if positions != sorted(positions):
            return False, 'Resume sections are in the wrong order.'

        return True, 'Valid official template resume.'

    def parse_official_resume_text(self, text: str) -> Dict:
        """Parse resume text produced by the official template."""
        headings = [
            'Professional Summary',
            'Work Experience',
            'Education',
            'Skills',
            'Projects',
            'Certifications'
        ]

        heading_map = {h.lower(): h for h in headings}
        sections = {heading: [] for heading in headings}
        current_heading = None

        lines = [line.strip() for line in text.splitlines()]
        pre_heading_lines = []
        for line in lines:
            if not line:
                continue
            if line.lower() in heading_map:
                break
            pre_heading_lines.append(line)

        name = pre_heading_lines[0] if pre_heading_lines else ''
        contact_block = ' | '.join(pre_heading_lines[1:]).strip() if len(pre_heading_lines) > 1 else ''

        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b'
        phone_pattern = r'(\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}'
        linkedin_pattern = r'linkedin\.com/(?:in|pub)/[^\s]+'

        email_match = re.search(email_pattern, text)
        phone_match = re.search(phone_pattern, text)
        linkedin_match = re.search(linkedin_pattern, text, flags=re.IGNORECASE)

        email = email_match.group(0) if email_match else ''
        phone = phone_match.group(0) if phone_match else ''
        linkedin = linkedin_match.group(0) if linkedin_match else ''

        address = contact_block
        address = re.sub(email_pattern, '', address)
        address = re.sub(phone_pattern, '', address)
        address = re.sub(linkedin_pattern, '', address, flags=re.IGNORECASE)
        address = re.sub(r'[|]+', ' ', address).strip()

        for line in lines:
            if not line:
                continue
            lower = line.lower()
            if lower in heading_map:
                current_heading = heading_map[lower]
                continue
            if current_heading:
                sections[current_heading].append(line)

        def section_text(heading):
            return '\n'.join(sections.get(heading, [])).strip()

        def parse_list_section(content):
            if not content:
                return []
            lines = [item.strip() for item in re.split(r'[\n,;•·]', content) if item.strip()]
            return [item for item in lines if item]

        def parse_education(content):
            entries = []
            if not content:
                return entries
            blocks = [block.strip() for block in re.split(r'\n{2,}', content) if block.strip()]
            for block in blocks:
                year_match = re.search(r'(\d{4}(?:\s*[–-]\s*(?:\d{4}|Present))?)', block)
                year = year_match.group(1).strip() if year_match else ''
                if year_match:
                    block = block.replace(year_match.group(0), '')
                parts = [part.strip() for part in re.split(r'\||–|—|-', block) if part.strip()]
                degree = ''
                field = ''
                school = ''
                if parts:
                    first = parts[0]
                    if ' in ' in first.lower():
                        degree, field = [p.strip() for p in first.split(' in ', 1)]
                    else:
                        degree = first
                if len(parts) > 1:
                    school = parts[1]
                entries.append({'degree': degree, 'field': field, 'school': school, 'year': year})
            return entries

        def parse_experience(content):
            entries = []
            if not content:
                return entries
            blocks = [block.strip() for block in re.split(r'\n{2,}', content) if block.strip()]
            for block in blocks:
                lines = [line.strip() for line in block.splitlines() if line.strip()]
                if not lines:
                    continue
                title = ''
                company = ''
                start = ''
                end = ''
                description = ''
                header = lines[0]
                if '|' in header:
                    title_part, right = [part.strip() for part in header.split('|', 1)]
                    if ' at ' in title_part.lower():
                        title, company = [part.strip() for part in title_part.rsplit(' at ', 1)]
                    else:
                        title = title_part
                    date_match = re.search(r'(\d{4}(?:\s*[–-]\s*(?:\d{4}|Present))?)', right)
                    if date_match:
                        start_end = date_match.group(1)
                        if '–' in start_end or '-' in start_end:
                            parts = re.split(r'\s*[–-]\s*', start_end)
                            start = parts[0].strip()
                            end = parts[1].strip() if len(parts) > 1 else ''
                elif ' at ' in header.lower():
                    title, rest = [part.strip() for part in header.split(' at ', 1)]
                    if '|' in rest:
                        company, date_part = [part.strip() for part in rest.split('|', 1)]
                        date_match = re.search(r'(\d{4}(?:\s*[–-]\s*(?:\d{4}|Present))?)', date_part)
                        if date_match:
                            start_end = date_match.group(1)
                            parts = re.split(r'\s*[–-]\s*', start_end)
                            start = parts[0].strip()
                            end = parts[1].strip() if len(parts) > 1 else ''
                    else:
                        company = rest
                else:
                    title = header
                if len(lines) > 1:
                    description = ' '.join(lines[1:])
                entries.append({
                    'title': title,
                    'company': company,
                    'start': start,
                    'end': end,
                    'description': description
                })
            return entries

        def parse_projects(content):
            entries = []
            if not content:
                return entries
            blocks = [block.strip() for block in re.split(r'\n{2,}', content) if block.strip()]
            for block in blocks:
                lines = [line.strip() for line in block.splitlines() if line.strip()]
                if not lines:
                    continue
                title = lines[0]
                description = ' '.join(lines[1:]) if len(lines) > 1 else ''
                entries.append({'title': title, 'description': description})
            return entries

        parsed_data = {
            'name': name,
            'email': email,
            'phone': phone,
            'address': address,
            'linkedin': linkedin,
            'summary': section_text('Professional Summary'),
            'skills': parse_list_section(section_text('Skills')),
            'education': parse_education(section_text('Education')),
            'experience': parse_experience(section_text('Work Experience')),
            'projects': parse_projects(section_text('Projects')),
            'certifications': parse_list_section(section_text('Certifications')),
            'raw_text': text
        }

        return parsed_data

    def _extract_personal_info(self, text: str) -> Dict:
        """Extract personal information from resume."""
        info = {}

        # Email pattern
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        email_match = re.search(email_pattern, text)
        if email_match:
            info['email'] = email_match.group()

        # Phone pattern (various formats)
        phone_pattern = r'(\+?\d{1,3}[-.\s]?)?\(?(\d{3})\)?[-.\s]?(\d{3})[-.\s]?(\d{4})'
        phone_match = re.search(phone_pattern, text)
        if phone_match:
            info['phone'] = phone_match.group()

        # LinkedIn pattern
        linkedin_pattern = r'linkedin\.com/in/[^\s]+'
        linkedin_match = re.search(linkedin_pattern, text, re.IGNORECASE)
        if linkedin_match:
            info['linkedin'] = linkedin_match.group()

        # Name (usually first line or prominent text)
        lines = text.split('\n')[:5]  # Check first 5 lines
        for line in lines:
            line = line.strip()
            if line and len(line.split()) <= 4 and not any(char.isdigit() for char in line):
                # Likely a name if it's short and has no numbers
                info['name'] = line
                break

        return info

    def _extract_skills(self, text: str) -> List[str]:
        """Extract skills from resume."""
        skills = []

        # Common skill sections
        skill_sections = ['skills', 'technical skills', 'competencies', 'expertise', 'proficiencies']

        # Look for skill sections
        for section in skill_sections:
            section_pattern = rf'(?i){section}[:\s]*\n?(.*?)(?:\n\n|\n[A-Z]|$)'
            match = re.search(section_pattern, text, re.DOTALL)
            if match:
                skills_text = match.group(1)
                # Split by common delimiters
                potential_skills = re.split(r'[,;•·\n]', skills_text)
                for skill in potential_skills:
                    skill = skill.strip()
                    if skill and len(skill) > 1 and len(skill) < 50:
                        skills.append(skill)

        # Remove duplicates and clean
        skills = list(set(skills))
        return [skill for skill in skills if skill]

    def _extract_experience(self, text: str) -> List[Dict]:
        """Extract work experience from resume."""
        experiences = []

        # Look for experience section
        exp_pattern = r'(?i)(?:experience|work experience|employment history|professional experience)[:\s]*\n?(.*?)(?:\n\n[A-Z]|\n[A-Z][A-Z]|$)'
        match = re.search(exp_pattern, text, re.DOTALL)

        if match:
            exp_text = match.group(1)

            # Split into individual experiences (look for date patterns or company names)
            # This is a simplified approach - real implementation would need more sophisticated parsing
            lines = exp_text.split('\n')
            current_exp = {}

            for line in lines:
                line = line.strip()
                if not line:
                    if current_exp:
                        experiences.append(current_exp)
                        current_exp = {}
                    continue

                # Check if line looks like a job title/company
                if len(line.split()) <= 10 and not any(char.isdigit() for char in line):
                    if 'title' not in current_exp:
                        current_exp['title'] = line
                    elif 'company' not in current_exp:
                        current_exp['company'] = line

                # Check for date patterns
                date_pattern = r'(\d{1,2}/\d{1,2}/\d{2,4}|\d{4}-\d{2}|\w+ \d{4})'
                dates = re.findall(date_pattern, line)
                if dates and 'dates' not in current_exp:
                    current_exp['dates'] = dates

            if current_exp:
                experiences.append(current_exp)

        return experiences

    def _extract_education(self, text: str) -> List[Dict]:
        """Extract education information."""
        education = []

        # Look for education section
        edu_pattern = r'(?i)(?:education|academic background|qualifications)[:\s]*\n?(.*?)(?:\n\n[A-Z]|\n[A-Z][A-Z]|$)'
        match = re.search(edu_pattern, text, re.DOTALL)

        if match:
            edu_text = match.group(1)
            # Simplified extraction - in practice, would need more sophisticated parsing
            education.append({
                'text': edu_text.strip(),
                'degree': self._extract_degrees(edu_text)
            })

        return education

    def _extract_certifications(self, text: str) -> List[str]:
        """Extract certifications."""
        certs = []

        # Look for certification section
        cert_pattern = r'(?i)(?:certifications?|certificates?)[:\s]*\n?(.*?)(?:\n\n[A-Z]|\n[A-Z][A-Z]|$)'
        match = re.search(cert_pattern, text, re.DOTALL)

        if match:
            cert_text = match.group(1)
            # Split by common delimiters
            potential_certs = re.split(r'[,;•·\n]', cert_text)
            for cert in potential_certs:
                cert = cert.strip()
                if cert and len(cert) > 3:
                    certs.append(cert)

        return certs

    def _extract_projects(self, text: str) -> List[Dict]:
        """Extract projects."""
        projects = []

        # Look for projects section
        proj_pattern = r'(?i)(?:projects?|personal projects?)[:\s]*\n?(.*?)(?:\n\n[A-Z]|\n[A-Z][A-Z]|$)'
        match = re.search(proj_pattern, text, re.DOTALL)

        if match:
            proj_text = match.group(1)
            # Simplified - would need better parsing in production
            projects.append({'description': proj_text.strip()})

        return projects

    def _extract_languages(self, text: str) -> List[str]:
        """Extract languages."""
        languages = []

        # Look for languages section
        lang_pattern = r'(?i)(?:languages?|language skills?)[:\s]*\n?(.*?)(?:\n\n[A-Z]|\n[A-Z][A-Z]|$)'
        match = re.search(lang_pattern, text, re.DOTALL)

        if match:
            lang_text = match.group(1)
            potential_langs = re.split(r'[,;•·\n]', lang_text)
            for lang in potential_langs:
                lang = lang.strip()
                if lang and len(lang) <= 20:
                    languages.append(lang)

        return languages

    def _extract_degrees(self, text: str) -> List[str]:
        """Extract degree information."""
        degrees = []

        # Common degree patterns
        degree_patterns = [
            r'(?:Bachelor|Master|PhD|Doctorate|Associate|B\.S\.|M\.S\.|B\.A\.|M\.A\.|MBA|MBA)(?:\s+of\s+|\s+in\s+)?[^\n,]*',
            r'(?:BSc|MSc|BEng|MEng)(?:\s+in\s+)?[^\n,]*'
        ]

        for pattern in degree_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            degrees.extend(matches)

        return list(set(degrees))

    def validate_pdf(self, file_path: str) -> bool:
        """
        Validate PDF file before processing.

        Args:
            file_path: Path to PDF file

        Returns:
            True if valid, False otherwise
        """
        try:
            # Check file size
            import os
            if os.path.getsize(file_path) > self.max_file_size:
                return False

            # Try to open with available method
            if HAS_FITZ:
                with fitz.open(file_path) as doc:
                    if len(doc) == 0:
                        return False

                    # Check if PDF has text content
                    has_text = False
                    for page in doc:
                        if page.get_text().strip():
                            has_text = True
                            break

                    return has_text
            else:
                # Use pdfplumber for validation
                with pdfplumber.open(file_path) as pdf:
                    if len(pdf.pages) == 0:
                        return False

                    # Check if any page has text
                    has_text = False
                    for page in pdf.pages:
                        if page.extract_text() and page.extract_text().strip():
                            has_text = True
                            break

                    return has_text

        except Exception as e:
            logger.error(f"PDF validation failed: {e}")
            return False


# Module-level functions for easy importing
_parser = PDFParser()

def extract_text_from_pdf(file_path: str) -> str:
    """Extract text from PDF file."""
    return _parser.extract_text_from_pdf(file_path)

def parse_resume_data(text: str) -> Dict:
    """Parse resume text into structured data."""
    return _parser.parse_resume_data(text)


def validate_pdf(file_path: str) -> bool:
    """Validate PDF file."""
    return _parser.validate_pdf(file_path)


def validate_official_template_text(text: str) -> (bool, str):
    """Validate official template resume text."""
    return _parser.validate_official_template_text(text)


def parse_official_resume_text(text: str) -> Dict:
    """Parse official template resume text into structured data."""
    return _parser.parse_official_resume_text(text)
