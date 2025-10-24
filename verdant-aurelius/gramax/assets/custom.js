/**
 * Aurelius Codex - Custom JavaScript
 * Enhanced functionality for the content manufacturing portal
 */

(function() {
    'use strict';

    // Initialize when DOM is ready
    document.addEventListener('DOMContentLoaded', function() {
        initializePortal();
    });

    function initializePortal() {
        addStageProgressIndicator();
        enhanceMetadataDisplay();
        addContentQualityIndicators();
        initializeSearchEnhancements();
        addNavigationEnhancements();
        initializeExportFunctionality();
        addContentInteractions();
    }

    /**
     * Add stage progress indicator to show current position in Seven Transmutations
     */
    function addStageProgressIndicator() {
        const stages = [
            { id: '00', name: 'Foundation', color: '#8B4513' },
            { id: '01', name: 'Market Understanding', color: '#4682B4' },
            { id: '02', name: 'Product Detailing', color: '#32CD32' },
            { id: '03', name: 'Compelling Copy', color: '#FF6347' },
            { id: '04', name: 'Email Strategy', color: '#9370DB' },
            { id: '05', name: 'Campaign Messaging', color: '#FF8C00' },
            { id: '06', name: 'Continual Interest', color: '#20B2AA' }
        ];

        // Detect current stage from URL or breadcrumbs
        const currentPath = window.location.pathname;
        const currentStage = detectCurrentStage(currentPath);

        // Create progress indicator
        const progressContainer = document.createElement('div');
        progressContainer.className = 'stage-progress';
        progressContainer.innerHTML = stages.map((stage, index) => {
            let status = 'pending';
            if (currentStage !== null) {
                if (index < currentStage) status = 'completed';
                else if (index === currentStage) status = 'current';
            }

            return `
                <div class="stage-step ${status}" data-stage="${stage.id}">
                    <div class="stage-number">${stage.id}</div>
                    <div class="stage-name">${stage.name}</div>
                </div>
            `;
        }).join('');

        // Insert after main heading
        const mainHeading = document.querySelector('h1');
        if (mainHeading) {
            mainHeading.parentNode.insertBefore(progressContainer, mainHeading.nextSibling);
        }
    }

    /**
     * Detect current stage from URL path
     */
    function detectCurrentStage(path) {
        const stageMatch = path.match(/\/(\d{2})-/);
        return stageMatch ? parseInt(stageMatch[1]) : null;
    }

    /**
     * Enhance metadata display with visual indicators
     */
    function enhanceMetadataDisplay() {
        // Find frontmatter metadata
        const metadataElements = document.querySelectorAll('[data-metadata]');
        
        metadataElements.forEach(element => {
            const metadata = JSON.parse(element.dataset.metadata);
            
            // Create enhanced metadata display
            const metadataContainer = document.createElement('div');
            metadataContainer.className = 'metadata enhanced';
            
            metadataContainer.innerHTML = `
                <div class="metadata-grid">
                    ${metadata.generated_at ? `
                        <div class="metadata-item">
                            <span class="metadata-label">Generated:</span>
                            <span class="metadata-value">${formatDate(metadata.generated_at)}</span>
                        </div>
                    ` : ''}
                    ${metadata.confidence_score ? `
                        <div class="metadata-item">
                            <span class="metadata-label">Confidence:</span>
                            <span class="metadata-value">
                                ${renderConfidenceBar(metadata.confidence_score)}
                            </span>
                        </div>
                    ` : ''}
                    ${metadata.model_used ? `
                        <div class="metadata-item">
                            <span class="metadata-label">Model:</span>
                            <span class="metadata-value">${metadata.model_used}</span>
                        </div>
                    ` : ''}
                    ${metadata.validation_score ? `
                        <div class="metadata-item">
                            <span class="metadata-label">Quality:</span>
                            <span class="metadata-value">
                                ${renderQualityIndicator(metadata.validation_score)}
                            </span>
                        </div>
                    ` : ''}
                </div>
            `;
            
            element.parentNode.insertBefore(metadataContainer, element);
            element.style.display = 'none';
        });
    }

    /**
     * Render confidence score as visual bar
     */
    function renderConfidenceBar(score) {
        const percentage = Math.round(score * 100);
        const color = score >= 0.8 ? '#32CD32' : score >= 0.6 ? '#FF8C00' : '#FF6347';
        
        return `
            <div class="confidence-bar">
                <div class="confidence-fill" style="width: ${percentage}%; background: ${color}"></div>
                <span class="confidence-text">${percentage}%</span>
            </div>
        `;
    }

    /**
     * Render quality score indicator
     */
    function renderQualityIndicator(score) {
        const stars = Math.round(score * 5);
        const starIcons = '★'.repeat(stars) + '☆'.repeat(5 - stars);
        
        return `
            <span class="quality-stars" title="Quality Score: ${score.toFixed(2)}">${starIcons}</span>
        `;
    }

    /**
     * Add content quality indicators throughout the page
     */
    function addContentQualityIndicators() {
        // Add quality badges to section headings
        const headings = document.querySelectorAll('h2, h3');
        
        headings.forEach(heading => {
            // Simulate quality scores (in real implementation, these would come from metadata)
            const qualityScore = Math.random() * 0.4 + 0.6; // 0.6-1.0 range
            
            const badge = document.createElement('span');
            badge.className = 'quality-badge';
            badge.innerHTML = renderQualityIndicator(qualityScore);
            badge.style.marginLeft = '10px';
            badge.style.fontSize = '0.8em';
            
            heading.appendChild(badge);
        });
    }

    /**
     * Enhance search functionality
     */
    function initializeSearchEnhancements() {
        const searchInput = document.querySelector('input[type="search"]');
        if (!searchInput) return;

        // Add search suggestions
        const suggestions = [
            'buyer personas', 'pain points', 'competitive analysis',
            'value proposition', 'brand voice', 'email sequences',
            'ad copy', 'retention hooks', 'campaign messaging'
        ];

        // Create suggestions dropdown
        const suggestionsContainer = document.createElement('div');
        suggestionsContainer.className = 'search-suggestions';
        suggestionsContainer.style.display = 'none';
        
        searchInput.parentNode.appendChild(suggestionsContainer);

        searchInput.addEventListener('focus', () => {
            showSearchSuggestions(suggestionsContainer, suggestions);
        });

        searchInput.addEventListener('blur', () => {
            setTimeout(() => {
                suggestionsContainer.style.display = 'none';
            }, 200);
        });
    }

    /**
     * Show search suggestions
     */
    function showSearchSuggestions(container, suggestions) {
        container.innerHTML = suggestions.map(suggestion => 
            `<div class="search-suggestion" onclick="performSearch('${suggestion}')">${suggestion}</div>`
        ).join('');
        container.style.display = 'block';
    }

    /**
     * Perform search with suggestion
     */
    function performSearch(query) {
        const searchInput = document.querySelector('input[type="search"]');
        if (searchInput) {
            searchInput.value = query;
            searchInput.form.submit();
        }
    }

    /**
     * Add navigation enhancements
     */
    function addNavigationEnhancements() {
        // Add keyboard navigation
        document.addEventListener('keydown', function(e) {
            if (e.ctrlKey || e.metaKey) {
                switch(e.key) {
                    case 'k':
                        e.preventDefault();
                        focusSearch();
                        break;
                    case 'b':
                        e.preventDefault();
                        toggleSidebar();
                        break;
                }
            }
        });

        // Add navigation shortcuts info
        addKeyboardShortcutsHelp();
    }

    /**
     * Focus search input
     */
    function focusSearch() {
        const searchInput = document.querySelector('input[type="search"]');
        if (searchInput) {
            searchInput.focus();
            searchInput.select();
        }
    }

    /**
     * Toggle sidebar visibility
     */
    function toggleSidebar() {
        const sidebar = document.querySelector('.sidebar');
        if (sidebar) {
            sidebar.classList.toggle('collapsed');
        }
    }

    /**
     * Add keyboard shortcuts help
     */
    function addKeyboardShortcutsHelp() {
        const helpButton = document.createElement('button');
        helpButton.className = 'help-button';
        helpButton.innerHTML = '?';
        helpButton.title = 'Keyboard Shortcuts';
        helpButton.onclick = showKeyboardShortcuts;
        
        document.body.appendChild(helpButton);
    }

    /**
     * Show keyboard shortcuts modal
     */
    function showKeyboardShortcuts() {
        const modal = document.createElement('div');
        modal.className = 'shortcuts-modal';
        modal.innerHTML = `
            <div class="modal-content">
                <h3>Keyboard Shortcuts</h3>
                <div class="shortcuts-list">
                    <div class="shortcut-item">
                        <kbd>Ctrl/Cmd + K</kbd>
                        <span>Focus search</span>
                    </div>
                    <div class="shortcut-item">
                        <kbd>Ctrl/Cmd + B</kbd>
                        <span>Toggle sidebar</span>
                    </div>
                    <div class="shortcut-item">
                        <kbd>Esc</kbd>
                        <span>Close modal</span>
                    </div>
                </div>
                <button onclick="this.parentElement.parentElement.remove()">Close</button>
            </div>
        `;
        
        document.body.appendChild(modal);
        
        // Close on Escape
        document.addEventListener('keydown', function(e) {
            if (e.key === 'Escape') {
                modal.remove();
            }
        });
    }

    /**
     * Initialize export functionality
     */
    function initializeExportFunctionality() {
        // Add export buttons to content sections
        const sections = document.querySelectorAll('section, .content-section');
        
        sections.forEach(section => {
            const exportButton = document.createElement('button');
            exportButton.className = 'export-button';
            exportButton.innerHTML = '📄 Export';
            exportButton.onclick = () => exportSection(section);
            
            const heading = section.querySelector('h1, h2, h3');
            if (heading) {
                heading.appendChild(exportButton);
            }
        });
    }

    /**
     * Export section as markdown
     */
    function exportSection(section) {
        const content = section.innerHTML;
        const title = section.querySelector('h1, h2, h3')?.textContent || 'Export';
        
        // Convert HTML to markdown (simplified)
        const markdown = htmlToMarkdown(content);
        
        // Create download
        const blob = new Blob([markdown], { type: 'text/markdown' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `${title.replace(/[^a-zA-Z0-9]/g, '-')}.md`;
        a.click();
        URL.revokeObjectURL(url);
    }

    /**
     * Simple HTML to Markdown conversion
     */
    function htmlToMarkdown(html) {
        // This is a simplified converter - in production, use a proper library
        return html
            .replace(/<h1[^>]*>(.*?)<\/h1>/gi, '# $1\n\n')
            .replace(/<h2[^>]*>(.*?)<\/h2>/gi, '## $1\n\n')
            .replace(/<h3[^>]*>(.*?)<\/h3>/gi, '### $1\n\n')
            .replace(/<p[^>]*>(.*?)<\/p>/gi, '$1\n\n')
            .replace(/<strong[^>]*>(.*?)<\/strong>/gi, '**$1**')
            .replace(/<em[^>]*>(.*?)<\/em>/gi, '*$1*')
            .replace(/<[^>]*>/g, ''); // Remove remaining HTML tags
    }

    /**
     * Add content interactions
     */
    function addContentInteractions() {
        // Add copy-to-clipboard for code blocks
        const codeBlocks = document.querySelectorAll('pre code');
        
        codeBlocks.forEach(block => {
            const copyButton = document.createElement('button');
            copyButton.className = 'copy-button';
            copyButton.innerHTML = '📋 Copy';
            copyButton.onclick = () => copyToClipboard(block.textContent);
            
            block.parentElement.style.position = 'relative';
            block.parentElement.appendChild(copyButton);
        });

        // Add expand/collapse for long sections
        const longSections = document.querySelectorAll('.content-section');
        
        longSections.forEach(section => {
            if (section.scrollHeight > 500) {
                section.classList.add('collapsible');
                
                const toggleButton = document.createElement('button');
                toggleButton.className = 'toggle-button';
                toggleButton.innerHTML = 'Show More';
                toggleButton.onclick = () => toggleSection(section, toggleButton);
                
                section.appendChild(toggleButton);
            }
        });
    }

    /**
     * Copy text to clipboard
     */
    function copyToClipboard(text) {
        navigator.clipboard.writeText(text).then(() => {
            showNotification('Copied to clipboard!');
        });
    }

    /**
     * Toggle section expansion
     */
    function toggleSection(section, button) {
        section.classList.toggle('expanded');
        button.innerHTML = section.classList.contains('expanded') ? 'Show Less' : 'Show More';
    }

    /**
     * Show notification
     */
    function showNotification(message) {
        const notification = document.createElement('div');
        notification.className = 'notification';
        notification.textContent = message;
        
        document.body.appendChild(notification);
        
        setTimeout(() => {
            notification.remove();
        }, 3000);
    }

    /**
     * Format date for display
     */
    function formatDate(dateString) {
        const date = new Date(dateString);
        return date.toLocaleDateString('en-US', {
            year: 'numeric',
            month: 'short',
            day: 'numeric'
        });
    }

    // Add CSS for custom elements
    const customStyles = `
        <style>
        .confidence-bar {
            display: inline-block;
            width: 100px;
            height: 16px;
            background: #eee;
            border-radius: 8px;
            position: relative;
            margin-right: 8px;
        }
        
        .confidence-fill {
            height: 100%;
            border-radius: 8px;
            transition: width 0.3s ease;
        }
        
        .confidence-text {
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 11px;
            font-weight: bold;
            color: #333;
        }
        
        .quality-stars {
            color: #FFD700;
            font-size: 1.2em;
        }
        
        .help-button {
            position: fixed;
            bottom: 20px;
            right: 20px;
            width: 40px;
            height: 40px;
            border-radius: 50%;
            background: var(--aurelius-primary);
            color: white;
            border: none;
            font-size: 18px;
            cursor: pointer;
            z-index: 1000;
        }
        
        .shortcuts-modal {
            position: fixed;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background: rgba(0,0,0,0.5);
            display: flex;
            align-items: center;
            justify-content: center;
            z-index: 2000;
        }
        
        .modal-content {
            background: white;
            padding: 2rem;
            border-radius: 8px;
            max-width: 400px;
        }
        
        .shortcut-item {
            display: flex;
            justify-content: space-between;
            margin: 0.5rem 0;
        }
        
        kbd {
            background: #f0f0f0;
            padding: 0.2rem 0.4rem;
            border-radius: 4px;
            font-family: monospace;
        }
        
        .copy-button, .export-button, .toggle-button {
            background: var(--aurelius-secondary);
            color: white;
            border: none;
            padding: 0.25rem 0.5rem;
            border-radius: 4px;
            cursor: pointer;
            font-size: 0.8rem;
            margin-left: 1rem;
        }
        
        .notification {
            position: fixed;
            top: 20px;
            right: 20px;
            background: var(--aurelius-primary);
            color: white;
            padding: 1rem;
            border-radius: 4px;
            z-index: 1500;
        }
        </style>
    `;
    
    document.head.insertAdjacentHTML('beforeend', customStyles);

})();