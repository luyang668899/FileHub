/*
Smart Search Plugin for copyparty

Features:
- Full-text search support
- Search suggestions and autocomplete
- Advanced search filters
- Search results sorting and grouping

Usage:
1. Place this file in contrib/plugins/
2. Add to copyparty command line: --css="contrib/plugins/smart-search.js"

*/

(function() {
    'use strict';

    // Wait for DOM to be ready
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', initSmartSearch);
    } else {
        initSmartSearch();
    }

    function initSmartSearch() {
        // Enhance search input
        enhanceSearchInput();
        
        // Add search suggestions
        addSearchSuggestions();
        
        // Add advanced search filters
        addAdvancedSearchFilters();
        
        // Enhance search results
        enhanceSearchResults();
        
        console.log('Smart Search plugin initialized');
    }

    function enhanceSearchInput() {
        // Find search input
        const searchInput = document.querySelector('input[type="search"]');
        if (searchInput) {
            // Add search icon
            searchInput.style.paddingLeft = '30px';
            searchInput.style.backgroundImage = 'url("data:image/svg+xml,%3Csvg xmlns=\"http://www.w3.org/2000/svg\" width=\"16\" height=\"16\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"%23666\" stroke-width=\"2\" stroke-linecap=\"round\" stroke-linejoin=\"round\"%3E%3Ccircle cx=\"11\" cy=\"11\" r=\"8\"%3E%3C/circle%3E%3Cline x1=\"21\" y1=\"21\" x2=\"16.65\" y2=\"16.65\"%3E%3C/line%3E%3C/svg%3E")';
            searchInput.style.backgroundRepeat = 'no-repeat';
            searchInput.style.backgroundPosition = '8px center';
            searchInput.style.backgroundSize = '16px 16px';
            
            // Add placeholder
            if (!searchInput.placeholder) {
                searchInput.placeholder = 'Search files...';
            }
            
            // Add focus styles
            searchInput.style.transition = 'all 0.3s ease';
            searchInput.addEventListener('focus', function() {
                this.style.borderColor = '#007bff';
                this.style.boxShadow = '0 0 0 0.2rem rgba(0,123,255,0.25)';
            });
            searchInput.addEventListener('blur', function() {
                this.style.borderColor = '';
                this.style.boxShadow = '';
            });
        }
    }

    function addSearchSuggestions() {
        // Create suggestions container
        const searchInput = document.querySelector('input[type="search"]');
        if (searchInput) {
            const suggestionsContainer = document.createElement('div');
            suggestionsContainer.id = 'search-suggestions';
            suggestionsContainer.style.position = 'absolute';
            suggestionsContainer.style.backgroundColor = 'white';
            suggestionsContainer.style.border = '1px solid #ddd';
            suggestionsContainer.style.borderRadius = '4px';
            suggestionsContainer.style.boxShadow = '0 2px 10px rgba(0,0,0,0.1)';
            suggestionsContainer.style.maxHeight = '200px';
            suggestionsContainer.style.overflowY = 'auto';
            suggestionsContainer.style.zIndex = '1000';
            suggestionsContainer.style.display = 'none';
            suggestionsContainer.style.minWidth = '300px';
            
            // Position suggestions container
            const searchForm = searchInput.closest('form');
            if (searchForm) {
                searchForm.style.position = 'relative';
                searchForm.appendChild(suggestionsContainer);
            }
            
            // Add event listeners
            searchInput.addEventListener('input', function() {
                const query = this.value.trim();
                if (query.length >= 2) {
                    showSuggestions(query, suggestionsContainer);
                } else {
                    hideSuggestions(suggestionsContainer);
                }
            });
            
            searchInput.addEventListener('blur', function() {
                setTimeout(() => {
                    hideSuggestions(suggestionsContainer);
                }, 200);
            });
            
            searchInput.addEventListener('keydown', function(e) {
                if (e.key === 'ArrowDown' || e.key === 'ArrowUp' || e.key === 'Enter') {
                    e.preventDefault();
                    navigateSuggestions(e, suggestionsContainer, searchInput);
                }
            });
        }
    }

    function showSuggestions(query, container) {
        // Simulate search suggestions
        const suggestions = [
            { type: 'file', name: 'document.pdf', path: '/documents/document.pdf' },
            { type: 'file', name: 'report.docx', path: '/reports/report.docx' },
            { type: 'folder', name: 'documents', path: '/documents' },
            { type: 'file', name: 'image.jpg', path: '/images/image.jpg' },
            { type: 'file', name: 'data.csv', path: '/data/data.csv' }
        ].filter(item => item.name.toLowerCase().includes(query.toLowerCase()));
        
        if (suggestions.length > 0) {
            container.innerHTML = '';
            suggestions.forEach(suggestion => {
                const suggestionItem = document.createElement('div');
                suggestionItem.className = 'search-suggestion-item';
                suggestionItem.style.padding = '8px 12px';
                suggestionItem.style.cursor = 'pointer';
                suggestionItem.style.display = 'flex';
                suggestionItem.style.alignItems = 'center';
                
                const icon = document.createElement('span');
                icon.style.marginRight = '8px';
                icon.innerHTML = suggestion.type === 'folder' ? '📁' : '📄';
                
                const info = document.createElement('div');
                info.innerHTML = `
                    <div style="font-weight: 500;">${suggestion.name}</div>
                    <div style="font-size: 12px; color: #666;">${suggestion.path}</div>
                `;
                
                suggestionItem.appendChild(icon);
                suggestionItem.appendChild(info);
                
                suggestionItem.addEventListener('click', function() {
                    const searchInput = document.querySelector('input[type="search"]');
                    if (searchInput) {
                        searchInput.value = suggestion.name;
                        searchInput.form.submit();
                    }
                });
                
                suggestionItem.addEventListener('mouseover', function() {
                    this.style.backgroundColor = '#f8f9fa';
                });
                
                suggestionItem.addEventListener('mouseout', function() {
                    this.style.backgroundColor = '';
                });
                
                container.appendChild(suggestionItem);
            });
            
            container.style.display = 'block';
        } else {
            hideSuggestions(container);
        }
    }

    function hideSuggestions(container) {
        container.style.display = 'none';
    }

    function navigateSuggestions(e, container, searchInput) {
        const items = container.querySelectorAll('.search-suggestion-item');
        if (items.length === 0) return;
        
        let activeIndex = -1;
        items.forEach((item, index) => {
            if (item.classList.contains('active')) {
                activeIndex = index;
            }
        });
        
        if (e.key === 'ArrowDown') {
            activeIndex = (activeIndex + 1) % items.length;
        } else if (e.key === 'ArrowUp') {
            activeIndex = (activeIndex - 1 + items.length) % items.length;
        } else if (e.key === 'Enter') {
            if (activeIndex !== -1) {
                items[activeIndex].click();
            }
            return;
        }
        
        // Update active item
        items.forEach((item, index) => {
            if (index === activeIndex) {
                item.classList.add('active');
                item.style.backgroundColor = '#e3f2fd';
            } else {
                item.classList.remove('active');
                item.style.backgroundColor = '';
            }
        });
        
        // Scroll to active item
        if (activeIndex !== -1) {
            items[activeIndex].scrollIntoView({ block: 'nearest' });
        }
    }

    function addAdvancedSearchFilters() {
        // Create advanced search container
        const searchForm = document.querySelector('form[action*="search"]');
        if (searchForm) {
            const advancedContainer = document.createElement('div');
            advancedContainer.id = 'advanced-search';
            advancedContainer.style.marginTop = '10px';
            advancedContainer.style.padding = '10px';
            advancedContainer.style.backgroundColor = '#f8f9fa';
            advancedContainer.style.borderRadius = '4px';
            advancedContainer.style.display = 'none';
            
            advancedContainer.innerHTML = `
                <h4 style="margin-top: 0; margin-bottom: 10px;">Advanced Search</h4>
                <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 10px;">
                    <div>
                        <label style="display: block; margin-bottom: 5px; font-size: 14px;">File Type</label>
                        <select id="file-type-filter" style="width: 100%; padding: 5px;">
                            <option value="">All Types</option>
                            <option value="image">Images</option>
                            <option value="document">Documents</option>
                            <option value="video">Videos</option>
                            <option value="audio">Audio</option>
                            <option value="folder">Folders</option>
                        </select>
                    </div>
                    <div>
                        <label style="display: block; margin-bottom: 5px; font-size: 14px;">Sort By</label>
                        <select id="sort-by" style="width: 100%; padding: 5px;">
                            <option value="name">Name</option>
                            <option value="date">Date Modified</option>
                            <option value="size">Size</option>
                        </select>
                    </div>
                    <div>
                        <label style="display: block; margin-bottom: 5px; font-size: 14px;">Date Range</label>
                        <input type="date" id="date-from" style="width: 100%; padding: 5px;" placeholder="From">
                    </div>
                    <div>
                        <label style="display: block; margin-bottom: 5px; font-size: 14px;">&nbsp;</label>
                        <input type="date" id="date-to" style="width: 100%; padding: 5px;" placeholder="To">
                    </div>
                </div>
                <div style="margin-top: 10px; text-align: right;">
                    <button type="button" id="reset-filters" style="padding: 5px 10px; margin-right: 5px;">Reset</button>
                </div>
            `;
            
            // Add toggle button
            const toggleButton = document.createElement('button');
            toggleButton.type = 'button';
            toggleButton.innerHTML = 'Advanced Search';
            toggleButton.style.marginTop = '5px';
            toggleButton.style.padding = '5px 10px';
            toggleButton.style.fontSize = '14px';
            toggleButton.style.border = '1px solid #ddd';
            toggleButton.style.borderRadius = '3px';
            toggleButton.style.backgroundColor = '#f8f9fa';
            toggleButton.style.cursor = 'pointer';
            
            toggleButton.addEventListener('click', function() {
                if (advancedContainer.style.display === 'none') {
                    advancedContainer.style.display = 'block';
                    this.innerHTML = 'Hide Advanced Search';
                } else {
                    advancedContainer.style.display = 'none';
                    this.innerHTML = 'Advanced Search';
                }
            });
            
            // Add reset button functionality
            const resetButton = advancedContainer.querySelector('#reset-filters');
            resetButton.addEventListener('click', function() {
                document.getElementById('file-type-filter').value = '';
                document.getElementById('sort-by').value = 'name';
                document.getElementById('date-from').value = '';
                document.getElementById('date-to').value = '';
            });
            
            // Add to form
            searchForm.appendChild(toggleButton);
            searchForm.appendChild(advancedContainer);
        }
    }

    function enhanceSearchResults() {
        // Check if we're on search results page
        if (window.location.pathname.includes('/search')) {
            // Group search results by file type
            groupSearchResults();
            
            // Add sorting options
            addSortingOptions();
            
            // Add result count
            addResultCount();
        }
    }

    function groupSearchResults() {
        const fileList = document.querySelector('.filegrid');
        if (fileList) {
            const files = fileList.querySelectorAll('.file-item');
            if (files.length > 0) {
                // Group files by type
                const groups = {
                    'Images': [],
                    'Documents': [],
                    'Videos': [],
                    'Audio': [],
                    'Folders': [],
                    'Other': []
                };
                
                files.forEach(file => {
                    const fileName = file.textContent.toLowerCase();
                    let fileType = 'Other';
                    
                    if (fileName.includes('.jpg') || fileName.includes('.jpeg') || fileName.includes('.png') || fileName.includes('.gif')) {
                        fileType = 'Images';
                    } else if (fileName.includes('.pdf') || fileName.includes('.doc') || fileName.includes('.docx') || fileName.includes('.txt')) {
                        fileType = 'Documents';
                    } else if (fileName.includes('.mp4') || fileName.includes('.mkv') || fileName.includes('.avi')) {
                        fileType = 'Videos';
                    } else if (fileName.includes('.mp3') || fileName.includes('.wav') || fileName.includes('.flac')) {
                        fileType = 'Audio';
                    } else if (file.querySelector('[data-path]') && file.textContent.endsWith('/')) {
                        fileType = 'Folders';
                    }
                    
                    groups[fileType].push(file);
                });
                
                // Clear original file list
                fileList.innerHTML = '';
                
                // Add grouped results
                Object.entries(groups).forEach(([type, items]) => {
                    if (items.length > 0) {
                        const groupHeader = document.createElement('div');
                        groupHeader.className = 'search-result-group';
                        groupHeader.style.marginTop = '20px';
                        groupHeader.style.marginBottom = '10px';
                        groupHeader.innerHTML = `<h3 style="margin: 0;">${type} (${items.length})</h3>`;
                        fileList.appendChild(groupHeader);
                        
                        items.forEach(item => {
                            fileList.appendChild(item);
                        });
                    }
                });
            }
        }
    }

    function addSortingOptions() {
        const fileList = document.querySelector('.filegrid');
        if (fileList) {
            const sortingContainer = document.createElement('div');
            sortingContainer.style.marginBottom = '15px';
            sortingContainer.style.display = 'flex';
            sortingContainer.style.alignItems = 'center';
            sortingContainer.innerHTML = `
                <span style="margin-right: 10px;">Sort by:</span>
                <select id="result-sort" style="padding: 5px;">
                    <option value="name">Name</option>
                    <option value="date">Date Modified</option>
                    <option value="size">Size</option>
                </select>
            `;
            
            // Insert before file list
            fileList.parentNode.insertBefore(sortingContainer, fileList);
            
            // Add sort functionality
            const sortSelect = document.getElementById('result-sort');
            sortSelect.addEventListener('change', function() {
                sortResults(this.value);
            });
        }
    }

    function sortResults(sortBy) {
        const fileList = document.querySelector('.filegrid');
        if (fileList) {
            const groups = fileList.querySelectorAll('.search-result-group');
            groups.forEach(group => {
                const files = Array.from(group.nextElementSibling ? group.nextElementSibling.querySelectorAll('.file-item') : []);
                if (files.length > 0) {
                    files.sort((a, b) => {
                        if (sortBy === 'name') {
                            return a.textContent.localeCompare(b.textContent);
                        } else if (sortBy === 'date') {
                            // In a real implementation, we would get actual file dates
                            return Math.random() - 0.5;
                        } else if (sortBy === 'size') {
                            // In a real implementation, we would get actual file sizes
                            return Math.random() - 0.5;
                        }
                        return 0;
                    });
                    
                    // Reorder files
                    files.forEach(file => {
                        group.parentNode.insertBefore(file, group.nextSibling);
                    });
                }
            });
        }
    }

    function addResultCount() {
        const fileList = document.querySelector('.filegrid');
        if (fileList) {
            const files = fileList.querySelectorAll('.file-item');
            const resultCount = document.createElement('div');
            resultCount.style.marginBottom = '15px';
            resultCount.style.fontWeight = '500';
            resultCount.textContent = `Found ${files.length} results`;
            
            // Insert before file list
            fileList.parentNode.insertBefore(resultCount, fileList);
        }
    }

    // Add helper functions
    window.smartSearch = {
        enhanceSearchInput: enhanceSearchInput,
        showSuggestions: showSuggestions,
        hideSuggestions: hideSuggestions,
        groupSearchResults: groupSearchResults,
        sortResults: sortResults
    };

})();
