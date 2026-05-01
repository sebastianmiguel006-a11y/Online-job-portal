/**
 * RESUME BUILDER JAVASCRIPT
 * 
 * Handles:
 * - Form binding to resume data model
 * - Live preview updates
 * - Data validation
 * - Dynamic form field management
 * - PDF export
 */

// Global state helpers
let formChanged = false;

/**
 * Initialize the resume builder
 */
function initializeResumeBuilder() {
    // Load existing resume data from the form or server
    loadResumeData();
    
    // Initialize form with data
    populateFormFromData();
    
    // Bind all form inputs to resume data
    setupFormBindings();
    
    // Setup character counters
    setupCharacterCounters();
    
    // Render initial preview
    updatePreview();
    
    // Setup auto-save
    setupAutoSave();
    
    console.log('Resume builder initialized');
}

/**
 * Load resume data from form or initialize empty
 */
function loadResumeData() {
    const formElement = document.getElementById('resumeForm');
    
    // Extract from form or use defaults
    resumeData = {
        contact_info: {
            full_name: formElement.querySelector('[data-bind="contact_info.full_name"]')?.value || '',
            email: formElement.querySelector('[data-bind="contact_info.email"]')?.value || '',
            phone: formElement.querySelector('[data-bind="contact_info.phone"]')?.value || '',
            location: formElement.querySelector('[data-bind="contact_info.location"]')?.value || '',
            linkedin: formElement.querySelector('[data-bind="contact_info.linkedin"]')?.value || '',
            website: formElement.querySelector('[data-bind="contact_info.website"]')?.value || ''
        },
        professional_summary: '',
        skills: [],
        experience: [],
        education: [],
        certifications: [],
        projects: [],
        template_type: 'modern'
    };
}

/**
 * Populate form fields from resume data
 */
function populateFormFromData() {
    const form = document.getElementById('resumeForm');
    
    // Contact info
    Object.keys(resumeData.contact_info).forEach(key => {
        const input = form.querySelector(`[data-bind="contact_info.${key}"]`);
        if (input) {
            input.value = resumeData.contact_info[key] || '';
        }
    });
    
    // Professional summary
    const summaryField = form.querySelector('[data-bind="professional_summary"]');
    if (summaryField) {
        summaryField.value = resumeData.professional_summary || '';
    }
    
    // Skills
    renderSkillsFields();
    
    // Experience
    renderExperienceFields();
    
    // Education
    renderEducationFields();
    
    // Certifications
    renderCertificationsFields();
    
    // Projects
    renderProjectsFields();
}

/**
 * Setup two-way data binding for form inputs
 */
function setupFormBindings() {
    const form = document.getElementById('resumeForm');
    
    // Basic field bindings
    form.querySelectorAll('[data-bind]').forEach(input => {
        input.addEventListener('change', handleFormChange);
        input.addEventListener('input', handleFormChange);
    });
}

/**
 * Handle form field changes - update data and preview
 */
function handleFormChange(e) {
    const input = e.target;
    const bindPath = input.getAttribute('data-bind');
    
    if (!bindPath) return;
    
    // Update resume data
    updateResumeData(bindPath, input.value);
    
    // Mark as changed
    formChanged = true;
    
    // Update preview
    updatePreview();
    
    // Update character counters
    updateCharCounters(input);
}

/**
 * Update resume data at nested path
 */
function updateResumeData(path, value) {
    const parts = path.split('.');
    let obj = resumeData;
    
    for (let i = 0; i < parts.length - 1; i++) {
        obj = obj[parts[i]];
    }
    
    obj[parts[parts.length - 1]] = value;
}

/**
 * Update live preview
 */
function updatePreview() {
    const previewContainer = document.getElementById('previewContainer');
    
    // Fetch and render template with current data
    fetch('/resume/builder/preview_render', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify(resumeData)
    })
    .then(response => {
        if (!response.ok) {
            console.error('Preview render failed');
            return;
        }
        return response.text();
    })
    .then(html => {
        if (html) {
            previewContainer.innerHTML = html;
        }
    })
    .catch(error => console.error('Error updating preview:', error));
}

/**
 * Render skills fields
 */
function renderSkillsFields() {
    const skillsList = document.getElementById('skillsList');
    if (!skillsList) {
        return;
    }

    skillsList.innerHTML = '';
    resumeData.skills = Array.isArray(resumeData.skills) ? resumeData.skills : [];

    resumeData.skills.forEach((skill, index) => {
        const skillField = createSkillField(skill, index);
        skillsList.appendChild(skillField);
    });
}

/**
 * Create a skill input field
 */
function createSkillField(skill = '', index) {
    const div = document.createElement('div');
    div.className = 'form-group';
    div.innerHTML = `
        <div style="display: flex; gap: 8px;">
            <input 
                type="text" 
                class="form-input" 
                value="${escapeHtml(skill)}"
                placeholder="e.g., JavaScript"
                maxlength="50"
                data-skill-index="${index}"
                onchange="updateSkill(${index}, this.value)"
                oninput="updateSkill(${index}, this.value)"
            />
            <button type="button" class="btn btn-secondary" onclick="removeSkill(${index})" style="width: 40px; padding: 0;">
                ✕
            </button>
        </div>
    `;
    return div;
}

/**
 * Add skill field
 */
function addSkillField() {
    resumeData.skills.push('');
    renderSkillsFields();
    updatePreview();
    formChanged = true;
}

/**
 * Update skill
 */
function updateSkill(index, value) {
    resumeData.skills[index] = value;
    updatePreview();
    formChanged = true;
}

/**
 * Remove skill
 */
function removeSkill(index) {
    resumeData.skills.splice(index, 1);
    renderSkillsFields();
    updatePreview();
    formChanged = true;
}

/**
 * Render experience fields
 */
function renderExperienceFields() {
    const experienceList = document.getElementById('experienceList');
    if (!experienceList) {
        return;
    }

    experienceList.innerHTML = '';
    resumeData.experience = Array.isArray(resumeData.experience) ? resumeData.experience : [];

    resumeData.experience.forEach((exp, index) => {
        const expField = createExperienceField(exp, index);
        experienceList.appendChild(expField);
    });
}

/**
 * Create experience entry card
 */
function createExperienceField(exp, index) {
    const div = document.createElement('div');
    div.className = 'entry-card';
    div.innerHTML = `
        <div class="entry-card-header">
            <div class="entry-card-title">${escapeHtml(exp.job_title || 'New Experience')}</div>
            <button type="button" class="entry-card-remove" onclick="removeExperience(${index})">✕</button>
        </div>
        
        <div class="form-row">
            <div class="form-group">
                <label>Job Title *</label>
                <input 
                    type="text" 
                    class="form-input" 
                    value="${escapeHtml(exp.job_title || '')}"
                    placeholder="e.g., Senior Developer"
                    maxlength="50"
                    onchange="updateExperience(${index}, 'job_title', this.value)"
                    oninput="updateExperienceTitle(${index}, this.value)"
                />
            </div>
            <div class="form-group">
                <label>Company *</label>
                <input 
                    type="text" 
                    class="form-input" 
                    value="${escapeHtml(exp.company_name || '')}"
                    placeholder="e.g., Acme Corp"
                    maxlength="50"
                    onchange="updateExperience(${index}, 'company_name', this.value)"
                />
            </div>
        </div>
        
        <div class="form-row">
            <div class="form-group">
                <label>Location</label>
                <input 
                    type="text" 
                    class="form-input" 
                    value="${escapeHtml(exp.location || '')}"
                    placeholder="e.g., New York, NY"
                    maxlength="50"
                    onchange="updateExperience(${index}, 'location', this.value)"
                />
            </div>
            <div class="form-group">
                <label>Start Date</label>
                <input 
                    type="month" 
                    class="form-input" 
                    value="${escapeHtml(exp.start_date || '')}"
                    placeholder="YYYY-MM"
                    onchange="updateExperience(${index}, 'start_date', this.value)"
                />
            </div>
        </div>
        
        <div class="form-row">
            <div class="form-group">
                <label>End Date</label>
                <input 
                    type="month" 
                    class="form-input" 
                    value="${escapeHtml(exp.end_date || '')}"
                    placeholder="YYYY-MM"
                    onchange="updateExperience(${index}, 'end_date', this.value)"
                    ${exp.is_current ? 'disabled' : ''}
                />
            </div>
            <div class="form-checkbox">
                <input 
                    type="checkbox" 
                    id="current_${index}" 
                    ${exp.is_current ? 'checked' : ''}
                    onchange="updateExperience(${index}, 'is_current', this.checked)"
                />
                <label for="current_${index}">Currently working here</label>
            </div>
        </div>
        
        <div class="form-group full">
            <label>Description</label>
            <textarea 
                class="form-textarea" 
                placeholder="Describe your responsibilities and achievements"
                maxlength="250"
                rows="4"
                onchange="updateExperience(${index}, 'description', this.value)"
                oninput="updateExperience(${index}, 'description', this.value)"
            >${escapeHtml(exp.description || '')}</textarea>
        </div>
    `;
    return div;
}

/**
 * Update experience entry
 */
function updateExperience(index, field, value) {
    resumeData.experience[index][field] = value;
    updatePreview();
    formChanged = true;
}

/**
 * Update experience title in card header (live)
 */
function updateExperienceTitle(index, value) {
    resumeData.experience[index].job_title = value;
    updatePreview();
    formChanged = true;
}

/**
 * Add experience field
 */
function addExperienceField() {
    resumeData.experience.push({
        job_title: '',
        company_name: '',
        location: '',
        start_date: '',
        end_date: '',
        is_current: false,
        description: ''
    });
    renderExperienceFields();
    updatePreview();
    formChanged = true;
}

/**
 * Remove experience
 */
function removeExperience(index) {
    resumeData.experience.splice(index, 1);
    renderExperienceFields();
    updatePreview();
    formChanged = true;
}

/**
 * Render education fields
 */
function renderEducationFields() {
    const educationList = document.getElementById('educationList');
    if (!educationList) {
        return;
    }

    educationList.innerHTML = '';
    resumeData.education = Array.isArray(resumeData.education) ? resumeData.education : [];

    resumeData.education.forEach((edu, index) => {
        const eduField = createEducationField(edu, index);
        educationList.appendChild(eduField);
    });
}

/**
 * Create education entry card
 */
function createEducationField(edu, index) {
    const div = document.createElement('div');
    div.className = 'entry-card';
    div.innerHTML = `
        <div class="entry-card-header">
            <div class="entry-card-title">${escapeHtml(edu.degree || 'New Education')}</div>
            <button type="button" class="entry-card-remove" onclick="removeEducation(${index})">✕</button>
        </div>
        
        <div class="form-row">
            <div class="form-group">
                <label>Degree *</label>
                <input 
                    type="text" 
                    class="form-input" 
                    value="${escapeHtml(edu.degree || '')}"
                    placeholder="e.g., Bachelor of Science"
                    maxlength="100"
                    onchange="updateEducation(${index}, 'degree', this.value)"
                    oninput="updateEducationTitle(${index}, this.value)"
                />
            </div>
            <div class="form-group">
                <label>Institution *</label>
                <input 
                    type="text" 
                    class="form-input" 
                    value="${escapeHtml(edu.institution || '')}"
                    placeholder="e.g., University Name"
                    maxlength="100"
                    onchange="updateEducation(${index}, 'institution', this.value)"
                />
            </div>
        </div>
        
        <div class="form-row">
            <div class="form-group">
                <label>Field of Study</label>
                <input 
                    type="text" 
                    class="form-input" 
                    value="${escapeHtml(edu.field_of_study || '')}"
                    placeholder="e.g., Computer Science"
                    maxlength="100"
                    onchange="updateEducation(${index}, 'field_of_study', this.value)"
                />
            </div>
            <div class="form-group">
                <label>Graduation Date</label>
                <input 
                    type="month" 
                    class="form-input" 
                    value="${escapeHtml(edu.graduation_date || '')}"
                    placeholder="YYYY-MM"
                    onchange="updateEducation(${index}, 'graduation_date', this.value)"
                />
            </div>
        </div>
        
        <div class="form-row">
            <div class="form-group">
                <label>GPA</label>
                <input 
                    type="text" 
                    class="form-input" 
                    value="${escapeHtml(edu.gpa || '')}"
                    placeholder="e.g., 3.8"
                    maxlength="10"
                    onchange="updateEducation(${index}, 'gpa', this.value)"
                />
            </div>
            <div class="form-group">
                <label>Honors</label>
                <input 
                    type="text" 
                    class="form-input" 
                    value="${escapeHtml(edu.honors || '')}"
                    placeholder="e.g., Cum Laude"
                    maxlength="100"
                    onchange="updateEducation(${index}, 'honors', this.value)"
                />
            </div>
        </div>
    `;
    return div;
}

/**
 * Update education
 */
function updateEducation(index, field, value) {
    resumeData.education[index][field] = value;
    updatePreview();
    formChanged = true;
}

/**
 * Update education title in card header
 */
function updateEducationTitle(index, value) {
    resumeData.education[index].degree = value;
    updatePreview();
    formChanged = true;
}

/**
 * Add education field
 */
function addEducationField() {
    resumeData.education.push({
        degree: '',
        institution: '',
        field_of_study: '',
        graduation_date: '',
        gpa: '',
        honors: ''
    });
    renderEducationFields();
    updatePreview();
    formChanged = true;
}

/**
 * Remove education
 */
function removeEducation(index) {
    resumeData.education.splice(index, 1);
    renderEducationFields();
    updatePreview();
    formChanged = true;
}

/**
 * Render certifications fields
 */
function renderCertificationsFields() {
    const certList = document.getElementById('certificationsList');
    if (!certList) {
        return;
    }

    certList.innerHTML = '';
    resumeData.certifications = Array.isArray(resumeData.certifications) ? resumeData.certifications : [];

    resumeData.certifications.forEach((cert, index) => {
        const certField = createCertificationField(cert, index);
        certList.appendChild(certField);
    });
}

/**
 * Create certification entry card
 */
function createCertificationField(cert, index) {
    const div = document.createElement('div');
    div.className = 'entry-card';
    div.innerHTML = `
        <div class="entry-card-header">
            <div class="entry-card-title">${escapeHtml(cert.title || 'New Certification')}</div>
            <button type="button" class="entry-card-remove" onclick="removeCertification(${index})">✕</button>
        </div>
        
        <div class="form-row">
            <div class="form-group">
                <label>Certification Title *</label>
                <input 
                    type="text" 
                    class="form-input" 
                    value="${escapeHtml(cert.title || '')}"
                    placeholder="e.g., AWS Solutions Architect"
                    maxlength="100"
                    onchange="updateCertification(${index}, 'title', this.value)"
                    oninput="updateCertificationTitle(${index}, this.value)"
                />
            </div>
            <div class="form-group">
                <label>Issuing Organization *</label>
                <input 
                    type="text" 
                    class="form-input" 
                    value="${escapeHtml(cert.issuer || '')}"
                    placeholder="e.g., Amazon"
                    maxlength="100"
                    onchange="updateCertification(${index}, 'issuer', this.value)"
                />
            </div>
        </div>
        
        <div class="form-row">
            <div class="form-group">
                <label>Issue Date</label>
                <input 
                    type="month" 
                    class="form-input" 
                    value="${escapeHtml(cert.issue_date || '')}"
                    placeholder="YYYY-MM"
                    onchange="updateCertification(${index}, 'issue_date', this.value)"
                />
            </div>
            <div class="form-group">
                <label>Expiration Date</label>
                <input 
                    type="month" 
                    class="form-input" 
                    value="${escapeHtml(cert.expiration_date || '')}"
                    placeholder="YYYY-MM"
                    onchange="updateCertification(${index}, 'expiration_date', this.value)"
                />
            </div>
        </div>
        
        <div class="form-group full">
            <label>Credential ID</label>
            <input 
                type="text" 
                class="form-input" 
                value="${escapeHtml(cert.credential_id || '')}"
                placeholder="Optional credential reference"
                maxlength="100"
                onchange="updateCertification(${index}, 'credential_id', this.value)"
            />
        </div>
    `;
    return div;
}

/**
 * Update certification
 */
function updateCertification(index, field, value) {
    resumeData.certifications[index][field] = value;
    updatePreview();
    formChanged = true;
}

/**
 * Update certification title in card header
 */
function updateCertificationTitle(index, value) {
    resumeData.certifications[index].title = value;
    updatePreview();
    formChanged = true;
}

/**
 * Add certification field
 */
function addCertificationField() {
    resumeData.certifications.push({
        title: '',
        issuer: '',
        issue_date: '',
        expiration_date: '',
        credential_id: ''
    });
    renderCertificationsFields();
    updatePreview();
    formChanged = true;
}

/**
 * Remove certification
 */
function removeCertification(index) {
    resumeData.certifications.splice(index, 1);
    renderCertificationsFields();
    updatePreview();
    formChanged = true;
}

/**
 * Render projects fields
 */
function renderProjectsFields() {
    const projectsList = document.getElementById('projectsList');
    if (!projectsList) {
        return;
    }

    projectsList.innerHTML = '';
    resumeData.projects = Array.isArray(resumeData.projects) ? resumeData.projects : [];

    resumeData.projects.forEach((proj, index) => {
        const projField = createProjectField(proj, index);
        projectsList.appendChild(projField);
    });
}

/**
 * Create project entry card
 */
function createProjectField(proj, index) {
    const div = document.createElement('div');
    div.className = 'entry-card';
    div.innerHTML = `
        <div class="entry-card-header">
            <div class="entry-card-title">${escapeHtml(proj.project_name || 'New Project')}</div>
            <button type="button" class="entry-card-remove" onclick="removeProject(${index})">✕</button>
        </div>
        
        <div class="form-row full">
            <div class="form-group">
                <label>Project Name *</label>
                <input 
                    type="text" 
                    class="form-input" 
                    value="${escapeHtml(proj.project_name || '')}"
                    placeholder="e.g., E-commerce Platform"
                    maxlength="100"
                    onchange="updateProject(${index}, 'project_name', this.value)"
                    oninput="updateProjectTitle(${index}, this.value)"
                />
            </div>
        </div>
        
        <div class="form-row">
            <div class="form-group">
                <label>Start Date</label>
                <input 
                    type="month" 
                    class="form-input" 
                    value="${escapeHtml(proj.start_date || '')}"
                    placeholder="YYYY-MM"
                    onchange="updateProject(${index}, 'start_date', this.value)"
                />
            </div>
            <div class="form-group">
                <label>End Date</label>
                <input 
                    type="month" 
                    class="form-input" 
                    value="${escapeHtml(proj.end_date || '')}"
                    placeholder="YYYY-MM"
                    onchange="updateProject(${index}, 'end_date', this.value)"
                />
            </div>
        </div>
        
        <div class="form-group full">
            <label>Description</label>
            <textarea 
                class="form-textarea" 
                placeholder="Describe the project, your role, and impact"
                maxlength="300"
                rows="3"
                onchange="updateProject(${index}, 'description', this.value)"
                oninput="updateProject(${index}, 'description', this.value)"
            >${escapeHtml(proj.description || '')}</textarea>
        </div>
        
        <div class="form-group full">
            <label>Technologies Used</label>
            <input 
                type="text" 
                class="form-input" 
                value="${escapeHtml(proj.technologies || '')}"
                placeholder="e.g., React, Node.js, MongoDB"
                maxlength="200"
                onchange="updateProject(${index}, 'technologies', this.value)"
            />
        </div>
        
        <div class="form-group full">
            <label>Project Link</label>
            <input 
                type="url" 
                class="form-input" 
                value="${escapeHtml(proj.link || '')}"
                placeholder="https://example.com"
                maxlength="200"
                onchange="updateProject(${index}, 'link', this.value)"
            />
        </div>
    `;
    return div;
}

/**
 * Update project
 */
function updateProject(index, field, value) {
    resumeData.projects[index][field] = value;
    updatePreview();
    formChanged = true;
}

/**
 * Update project title in card header
 */
function updateProjectTitle(index, value) {
    resumeData.projects[index].project_name = value;
    updatePreview();
    formChanged = true;
}

/**
 * Add project field
 */
function addProjectField() {
    resumeData.projects.push({
        project_name: '',
        description: '',
        technologies: '',
        start_date: '',
        end_date: '',
        link: ''
    });
    renderProjectsFields();
    updatePreview();
    formChanged = true;
}

/**
 * Remove project
 */
function removeProject(index) {
    resumeData.projects.splice(index, 1);
    renderProjectsFields();
    updatePreview();
    formChanged = true;
}

/**
 * Setup character counters
 */
function setupCharacterCounters() {
    const counters = document.querySelectorAll('[data-counter-for]');
    counters.forEach(counter => {
        const fieldId = counter.getAttribute('data-counter-for');
        const field = document.getElementById(fieldId);
        if (field) {
            field.addEventListener('input', () => updateCharCounters(field, counter));
        }
    });
}

/**
 * Update character counters
 */
function updateCharCounters(input, counter) {
    if (!counter) {
        counter = document.querySelector(`[data-counter-for="${input.id}"]`);
    }
    
    if (counter) {
        const max = input.getAttribute('maxlength') || '500';
        const current = input.value.length;
        counter.textContent = `${current} / ${max}`;
    }
}

/**
 * Save resume to server
 */
function saveResume() {
    const btn = document.getElementById('saveBtn');
    btn.classList.add('loading');
    
    fetch('/resume/builder/save', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify(resumeData)
    })
    .then(response => response.json())
    .then(data => {
        btn.classList.remove('loading');
        if (data.success) {
            showSuccessMessage('Resume saved successfully!');
            formChanged = false;
        } else {
            showErrorMessage(data.error || 'Failed to save resume');
        }
    })
    .catch(error => {
        btn.classList.remove('loading');
        console.error('Error:', error);
        showErrorMessage('Error saving resume');
    });
}

/**
 * Export resume as PDF
 */
function exportPdf() {
    const btn = document.getElementById('exportPdfBtn');
    btn.classList.add('loading');
    
    fetch('/resume/builder/export_pdf', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify(resumeData)
    })
    .then(response => {
        if (response.ok) {
            return response.blob();
        }
        throw new Error('Failed to export PDF');
    })
    .then(blob => {
        btn.classList.remove('loading');
        
        // Create download link
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `${resumeData.contact_info.full_name.replace(/\s+/g, '_')}_Resume.pdf`;
        document.body.appendChild(a);
        a.click();
        window.URL.revokeObjectURL(url);
        document.body.removeChild(a);
        
        showSuccessMessage('Resume exported as PDF!');
    })
    .catch(error => {
        btn.classList.remove('loading');
        console.error('Error:', error);
        showErrorMessage('Error exporting PDF');
    });
}

/**
 * Toggle preview visibility
 */
function togglePreview() {
    const preview = document.querySelector('.builder-panel-preview');
    preview.style.display = preview.style.display === 'none' ? 'flex' : 'none';
}

/**
 * Setup auto-save
 */
function setupAutoSave() {
    // Auto-save every 30 seconds if data has changed
    setInterval(() => {
        if (formChanged) {
            console.log('Auto-saving resume...');
            saveResume();
        }
    }, 30000);
}

/**
 * Show success message
 */
function showSuccessMessage(message) {
    const msg = document.createElement('div');
    msg.className = 'success-message show';
    msg.textContent = message;
    
    const form = document.getElementById('resumeForm');
    form.parentElement.insertBefore(msg, form);
    
    setTimeout(() => {
        msg.remove();
    }, 3000);
}

/**
 * Show error message
 */
function showErrorMessage(message) {
    const msg = document.createElement('div');
    msg.className = 'error-message show';
    msg.textContent = message;
    
    const form = document.getElementById('resumeForm');
    form.parentElement.insertBefore(msg, form);
    
    setTimeout(() => {
        msg.remove();
    }, 5000);
}

/**
 * Escape HTML entities
 */
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

/**
 * Close PDF modal
 */
function closePdfModal() {
    const modal = document.getElementById('pdfModal');
    modal.style.display = 'none';
}

/**
 * Download PDF
 */
function downloadPdf() {
    // This would be handled by the export function
    closePdfModal();
}
