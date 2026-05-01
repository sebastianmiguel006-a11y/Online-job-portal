# Professional Resume Builder System

## Overview

This is a production-grade resume builder system built with a **fixed template architecture** where design is locked and only user content is editable.

**Core Philosophy:** 
- Template controls design, layout, and structure
- User controls only personal information
- All resumes maintain professional consistency
- No layout destruction possible

---

## System Architecture

```
Resume Builder System
├── Data Model Layer
│   └── services/resume_template_engine.py
│       ├── ResumeData (complete resume structure)
│       ├── ResumeValidator (validation & sanitization)
│       └── Data Classes (Contact, Experience, Education, etc)
│
├── Frontend Layer
│   ├── templates/jobseeker/resume_new_builder.html (main page)
│   ├── templates/components/resume_form.html (edit form)
│   ├── templates/components/resume_template_modern.html (fixed template)
│   └── static/
│       ├── resume_builder.js (form logic & real-time sync)
│       ├── resume_builder.css (layout)
│       ├── resume_form.css (form styling)
│       └── resume_template.css (template design - LOCKED)
│
├── Backend Layer
│   └── routes/resume_routes.py
│       ├── /resume/builder (main page)
│       ├── /resume/builder/preview_render (template rendering)
│       ├── /resume/builder/save (database save)
│       └── /resume/builder/export_pdf (PDF generation)
│
└── Database
    └── resumes table (stores JSON-serialized ResumeData)
```

---

## Data Model

### ResumeData Structure

```python
ResumeData
├── contact_info (ContactInfo)
│   ├── full_name
│   ├── email
│   ├── phone
│   ├── location
│   ├── linkedin
│   └── website
├── professional_summary (str)
├── skills (List[str])
├── experience (List[ExperienceEntry])
│   ├── job_title
│   ├── company_name
│   ├── location
│   ├── start_date
│   ├── end_date
│   ├── is_current
│   └── description
├── education (List[EducationEntry])
│   ├── degree
│   ├── institution
│   ├── field_of_study
│   ├── graduation_date
│   ├── gpa
│   └── honors
├── certifications (List[CertificationEntry])
│   ├── title
│   ├── issuer
│   ├── issue_date
│   ├── expiration_date
│   └── credential_id
├── projects (List[ProjectEntry])
│   ├── project_name
│   ├── description
│   ├── technologies
│   ├── start_date
│   ├── end_date
│   └── link
└── template_type (TemplateType)
```

### Validation

The `ResumeValidator` class ensures:
- Required fields are present
- Data length limits (prevents template overflow)
- Max entries per section (max 10 jobs, 5 education, etc)
- HTML/JS injection prevention (sanitization)
- Consistent data format

---

## UI Layout

### Two-Panel Architecture

```
┌─────────────────────────────────────────────────────┐
│                    Resume Builder                    │
├──────────────────────┬──────────────────────────────┤
│                      │                              │
│   LEFT PANEL         │     RIGHT PANEL              │
│   (Form Editor)      │     (Live Preview)           │
│                      │                              │
│  ┌────────────────┐  │  ┌──────────────────────┐   │
│  │ Contact Info   │  │  │                      │   │
│  │  • Name        │  │  │   8.5" x 11" A4      │   │
│  │  • Email       │  │  │   Professional       │   │
│  │  • Phone       │  │  │   Resume Template    │   │
│  └────────────────┘  │  │   (LOCKED DESIGN)    │   │
│                      │  │                      │   │
│  ┌────────────────┐  │  │   Real-time Updates  │   │
│  │ Skills         │  │  │   as you edit        │   │
│  │  + Add Skill   │  │  │                      │   │
│  └────────────────┘  │  └──────────────────────┘   │
│                      │                              │
│  ┌────────────────┐  │                              │
│  │ Experience     │  │                              │
│  │  + Add Job     │  │                              │
│  └────────────────┘  │                              │
│                      │                              │
│  [Save] [Export PDF] │                              │
│                      │                              │
└──────────────────────┴──────────────────────────────┘
```

---

## Data Flow

### Form Input → Live Preview

```
User types in form field
    ↓
JavaScript event listener (input/change)
    ↓
Update resumeData object
    ↓
POST /resume/builder/preview_render
    ↓
Python renders Jinja2 template with data
    ↓
Template HTML returned
    ↓
Update preview DOM
    ↓
User sees live preview instantly
```

### Save Flow

```
User clicks "Save Resume"
    ↓
Validate resumeData (ResumeValidator)
    ↓
Sanitize all user inputs
    ↓
POST /resume/builder/save
    ↓
Validate on server again
    ↓
Serialize to JSON
    ↓
Save to database (resumes table)
    ↓
Return success message
```

### Export PDF Flow

```
User clicks "Export as PDF"
    ↓
POST /resume/builder/export_pdf
    ↓
Validate resume data
    ↓
Render HTML template
    ↓
Inject CSS styles
    ↓
Use pdfkit/wkhtmltopdf to generate PDF
    ↓
Return as file download
```

---

## Key Features

### 1. Fixed Template Architecture
- Design locked - users cannot break layout
- Template CSS is separate from form CSS
- All styling in `resume_template.css` (production-ready)
- Users only see form inputs and preview

### 2. Live Preview Binding
- Real-time synchronization (0 delay)
- Preview updates instantly as user types
- No page refresh needed
- Smooth user experience

### 3. Dynamic Field Management
- Add/remove skills, jobs, education, etc
- Only add entries WITHIN sections
- Cannot delete entire sections
- Max limits prevent overflow

### 4. Validation System
- Client-side validation (form feedback)
- Server-side validation (security)
- Character limits (prevent template overflow)
- Required field checks
- Data sanitization (XSS prevention)

### 5. Multi-Page Support
- Automatic page breaks when needed
- Consistent margins and formatting
- Template styling preserved across pages
- Professional appearance maintained

### 6. Professional PDF Export
- Exports exactly as template appears
- Preserves typography, spacing, layout
- Use pdfkit/wkhtmltopdf (requires installation)
- Proper A4/Letter sizing
- Print-ready quality

### 7. Auto-Save
- Saves resume every 30 seconds if changed
- Silent background save
- No interruption to user workflow
- Lost work prevention

---

## Templates

### resume_new_builder.html
Main builder page combining form and preview panels.

### resume_form.html
Reusable form component with all input fields.

### resume_template_modern.html
Fixed professional template (Jinja2).
Renders resume with locked design.

Can add more templates:
- `resume_template_corporate.html`
- `resume_template_minimal.html`
- etc.

---

## Styling System

### CSS Files
1. `resume_template.css` - LOCKED template design
2. `resume_form.css` - Form input styling
3. `resume_builder.css` - Layout (two-panel system)

### CSS Variables (for consistency)
```css
--color-primary: #1a1a1a
--color-secondary: #4a4a4a
--color-accent: #0066cc
--color-light: #f5f5f5
--font-family-sans: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif
```

### Design Principles
- Professional appearance
- Consistent spacing (8px grid)
- Readable typography
- Proper contrast ratios
- Responsive (but 8.5" x 11" is primary)

---

## JavaScript Logic

### resume_builder.js

Key functions:
- `initializeResumeBuilder()` - Setup
- `updatePreview()` - Refresh preview
- `addSkillField()`, `removeSkill()` - Skill management
- `addExperienceField()`, `removeExperience()` - Job management
- `addEducationField()`, `removeEducation()` - Education management
- `saveResume()` - Save to database
- `exportPdf()` - Export as PDF
- `updateResumeData()` - Update nested data structure
- `handleFormChange()` - Event listener for form changes

### Data Binding
Two-way binding via `data-bind` attributes:
```html
<input data-bind="contact_info.full_name" />
```

Automatically updates `resumeData` object on change.

---

## Backend Routes

### GET /resume/builder
Main resume builder page.
Loads existing resume or initializes new one.

### POST /resume/builder/preview_render
Receives JSON resume data.
Renders and returns HTML template.
Used for live preview updates.

### POST /resume/builder/save
Receives JSON resume data.
Validates and sanitizes.
Saves to database.
Returns success/error.

### POST /resume/builder/export_pdf
Receives JSON resume data.
Validates data.
Generates PDF file.
Returns downloadable PDF.

---

## Database

### Resumes Table
```sql
CREATE TABLE resumes (
    id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    title VARCHAR(255),
    content LONGTEXT,  -- JSON serialized ResumeData
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
);
```

Resume content stored as JSON:
```json
{
    "contact_info": {
        "full_name": "John Doe",
        "email": "john@example.com",
        ...
    },
    "professional_summary": "...",
    "skills": ["JavaScript", "Python", ...],
    "experience": [...],
    ...
}
```

---

## Installation & Setup

### Requirements
```
Flask==3.0.0
pdfkit==1.0.0
[install wkhtmltopdf separately]
```

### Install wkhtmltopdf (for PDF export)
**Windows:**
```bash
# Download from: https://wkhtmltopdf.org/downloads.html
# Or use Chocolatey:
choco install wkhtmltopdf
```

**macOS:**
```bash
brew install wkhtmltopdf
```

**Linux:**
```bash
sudo apt-get install wkhtmltopdf
```

### Run Builder
```python
@app.route('/resume/builder')
def resume_builder():
    # Available at http://localhost:5000/resume/builder
```

---

## Future Enhancements

### Template Management
1. Add more templates (Corporate, Minimal, Creative)
2. Template versioning system
3. Admin panel to upload custom templates
4. Template preview library

### Advanced Features
1. Drag-drop file upload for photo
2. Spell checking
3. ATS optimization suggestions
4. Template switching (keep same data)
5. Resume comparison/versioning
6. Collaborative editing
7. Multi-language support
8. Print preview

### Developer Features
1. REST API for resume operations
2. Webhook integrations
3. Custom field definitions
4. Template customization API
5. Analytics/usage tracking

---

## Code Standards

### Python
- Type hints for all functions
- Docstrings for classes and functions
- Input validation at every entry point
- Error handling with meaningful messages
- Consistent naming conventions

### JavaScript
- Modular function design
- Event-driven architecture
- Clear variable names
- Comments for complex logic
- No global pollution

### HTML/CSS
- Semantic HTML structure
- BEM naming for CSS classes
- Mobile-responsive design
- Accessibility compliance (WCAG 2.1)
- Print stylesheet

---

## Security Considerations

### Data Validation
- Client-side: Immediate feedback
- Server-side: Security enforcement
- No trusting client input

### XSS Prevention
- HTML entity escaping in template
- Sanitization in ResumeValidator
- Content Security Policy ready

### CSRF Protection
- Flask sessions for authentication
- CSRF tokens on forms

### Rate Limiting
- Not yet implemented
- Consider for production

---

## Testing

### Unit Tests
- ResumeValidator validation logic
- ResumeData serialization/deserialization
- Template rendering with edge cases

### Integration Tests
- Full form → save → database flow
- PDF export functionality
- Multi-section management

### Manual Testing
1. Fill form completely
2. Verify preview updates in real-time
3. Save and reload page
4. Export as PDF
5. Check PDF formatting

---

## Troubleshooting

### Preview Not Updating
- Check browser console for JavaScript errors
- Verify `/resume/builder/preview_render` endpoint
- Check network tab for failed requests

### Save Failing
- Server-side validation errors in response
- Check database connection
- Verify user authentication

### PDF Export Not Working
- wkhtmltopdf not installed
- Check pdfkit configuration
- Browser console errors

### CSS Not Loading
- Clear browser cache
- Verify static file paths
- Check Flask static folder configuration

---

## Production Checklist

- [ ] wkhtmltopdf installed on server
- [ ] Static files minified
- [ ] Rate limiting configured
- [ ] CSRF tokens enabled
- [ ] Database backups scheduled
- [ ] Error logging configured
- [ ] PDF export tested
- [ ] Multi-browser testing
- [ ] Mobile responsive tested
- [ ] Accessibility audit

---

## Support & Contribution

For issues, feature requests, or improvements:
1. Document the issue clearly
2. Include steps to reproduce
3. Provide test data if possible
4. Follow code standards
5. Submit pull request with explanation

---

**Last Updated:** May 1, 2026
**System Version:** 1.0.0 (Production Ready)
**Author:** Final Project Team
