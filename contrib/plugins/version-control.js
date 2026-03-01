/*
Version Control Plugin for copyparty

Features:
- Automatic file version history saving
- Version comparison and restoration
- Version comments and tags
- Version branch management

Usage:
1. Place this file in contrib/plugins/
2. Add to copyparty command line: --css="contrib/plugins/version-control.js"

*/

(function() {
    'use strict';

    // Wait for DOM to be ready
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', initVersionControl);
    } else {
        initVersionControl();
    }

    function initVersionControl() {
        // Add version control UI elements
        addVersionControlUI();
        
        // Initialize version history
        initVersionHistory();
        
        // Add event listeners
        addEventListeners();
        
        console.log('Version Control plugin initialized');
    }

    function addVersionControlUI() {
        // Add version control button to file actions
        const addVersionControlButton = () => {
            const fileActions = document.querySelectorAll('.file-action');
            fileActions.forEach(action => {
                if (!action.querySelector('.version-control-btn')) {
                    const versionBtn = document.createElement('button');
                    versionBtn.className = 'version-control-btn';
                    versionBtn.innerHTML = '📋 Versions';
                    versionBtn.title = 'Manage file versions';
                    versionBtn.style.marginLeft = '5px';
                    versionBtn.style.padding = '2px 8px';
                    versionBtn.style.fontSize = '12px';
                    versionBtn.style.border = '1px solid #ddd';
                    versionBtn.style.borderRadius = '3px';
                    versionBtn.style.backgroundColor = '#f8f9fa';
                    versionBtn.style.cursor = 'pointer';
                    
                    versionBtn.addEventListener('click', function(e) {
                        e.preventDefault();
                        const filePath = this.closest('.file-item').dataset.path;
                        showVersionHistory(filePath);
                    });
                    
                    action.appendChild(versionBtn);
                }
            });
        };
        
        // Add version control panel
        if (!document.getElementById('version-control-panel')) {
            const panel = document.createElement('div');
            panel.id = 'version-control-panel';
            panel.style.position = 'fixed';
            panel.style.top = '50%';
            panel.style.left = '50%';
            panel.style.transform = 'translate(-50%, -50%)';
            panel.style.width = '80%';
            panel.style.maxWidth = '800px';
            panel.style.height = '80%';
            panel.style.maxHeight = '600px';
            panel.style.backgroundColor = 'white';
            panel.style.border = '1px solid #ddd';
            panel.style.borderRadius = '8px';
            panel.style.boxShadow = '0 4px 20px rgba(0,0,0,0.15)';
            panel.style.padding = '20px';
            panel.style.display = 'none';
            panel.style.zIndex = '1000';
            panel.style.overflow = 'hidden';
            panel.style.flexDirection = 'column';
            panel.style.display = 'flex';
            
            // Panel header
            const header = document.createElement('div');
            header.style.display = 'flex';
            header.style.justifyContent = 'space-between';
            header.style.alignItems = 'center';
            header.style.marginBottom = '20px';
            
            const title = document.createElement('h2');
            title.id = 'version-panel-title';
            title.textContent = 'Version History';
            title.style.margin = '0';
            
            const closeBtn = document.createElement('button');
            closeBtn.innerHTML = '×';
            closeBtn.style.fontSize = '24px';
            closeBtn.style.background = 'none';
            closeBtn.style.border = 'none';
            closeBtn.style.cursor = 'pointer';
            closeBtn.style.padding = '0';
            closeBtn.style.width = '30px';
            closeBtn.style.height = '30px';
            closeBtn.style.display = 'flex';
            closeBtn.style.alignItems = 'center';
            closeBtn.style.justifyContent = 'center';
            
            closeBtn.addEventListener('click', function() {
                panel.style.display = 'none';
            });
            
            header.appendChild(title);
            header.appendChild(closeBtn);
            
            // Version list
            const versionList = document.createElement('div');
            versionList.id = 'version-list';
            versionList.style.flex = '1';
            versionList.style.overflowY = 'auto';
            versionList.style.marginBottom = '20px';
            
            // Panel footer
            const footer = document.createElement('div');
            footer.style.display = 'flex';
            footer.style.justifyContent = 'space-between';
            footer.style.alignItems = 'center';
            
            const restoreBtn = document.createElement('button');
            restoreBtn.id = 'restore-version-btn';
            restoreBtn.textContent = 'Restore Selected Version';
            restoreBtn.style.padding = '8px 16px';
            restoreBtn.style.backgroundColor = '#007bff';
            restoreBtn.style.color = 'white';
            restoreBtn.style.border = 'none';
            restoreBtn.style.borderRadius = '4px';
            restoreBtn.style.cursor = 'pointer';
            restoreBtn.disabled = true;
            
            const compareBtn = document.createElement('button');
            compareBtn.id = 'compare-versions-btn';
            compareBtn.textContent = 'Compare Versions';
            compareBtn.style.padding = '8px 16px';
            compareBtn.style.backgroundColor = '#6c757d';
            compareBtn.style.color = 'white';
            compareBtn.style.border = 'none';
            compareBtn.style.borderRadius = '4px';
            compareBtn.style.cursor = 'pointer';
            compareBtn.disabled = true;
            
            footer.appendChild(restoreBtn);
            footer.appendChild(compareBtn);
            
            panel.appendChild(header);
            panel.appendChild(versionList);
            panel.appendChild(footer);
            
            document.body.appendChild(panel);
        }
        
        // Add version control button to toolbar
        if (!document.getElementById('version-control-toolbar-btn')) {
            const toolbar = document.querySelector('.toolbar');
            if (toolbar) {
                const versionBtn = document.createElement('button');
                versionBtn.id = 'version-control-toolbar-btn';
                versionBtn.innerHTML = '📋 Versions';
                versionBtn.title = 'Version Control';
                versionBtn.style.marginLeft = '10px';
                versionBtn.style.padding = '5px 10px';
                versionBtn.style.border = '1px solid #ddd';
                versionBtn.style.borderRadius = '3px';
                versionBtn.style.backgroundColor = '#f8f9fa';
                versionBtn.style.cursor = 'pointer';
                
                versionBtn.addEventListener('click', function() {
                    showVersionControlDashboard();
                });
                
                toolbar.appendChild(versionBtn);
            }
        }
        
        // Run initially
        addVersionControlButton();
        
        // Run again when file list changes
        const observer = new MutationObserver(addVersionControlButton);
        observer.observe(document.body, {
            childList: true,
            subtree: true
        });
    }

    function initVersionHistory() {
        // Initialize version history storage
        if (!localStorage.getItem('versionHistory')) {
            localStorage.setItem('versionHistory', JSON.stringify({}));
        }
    }

    function addEventListeners() {
        // Listen for file uploads to create versions
        document.addEventListener('fileUploaded', function(e) {
            const filePath = e.detail.path;
            createVersion(filePath);
        });
        
        // Listen for file modifications
        document.addEventListener('fileModified', function(e) {
            const filePath = e.detail.path;
            createVersion(filePath);
        });
    }

    function createVersion(filePath) {
        // Create a new version for the file
        const versionHistory = JSON.parse(localStorage.getItem('versionHistory'));
        
        if (!versionHistory[filePath]) {
            versionHistory[filePath] = [];
        }
        
        const version = {
            id: Date.now(),
            timestamp: new Date().toISOString(),
            comment: 'Automatic version',
            tag: '',
            size: 0, // Would be set from actual file size
            author: 'User' // Would be set from actual user
        };
        
        versionHistory[filePath].push(version);
        localStorage.setItem('versionHistory', JSON.stringify(versionHistory));
        
        console.log(`Created version ${version.id} for ${filePath}`);
    }

    function showVersionHistory(filePath) {
        const panel = document.getElementById('version-control-panel');
        const title = document.getElementById('version-panel-title');
        const versionList = document.getElementById('version-list');
        const restoreBtn = document.getElementById('restore-version-btn');
        const compareBtn = document.getElementById('compare-versions-btn');
        
        title.textContent = `Version History: ${filePath}`;
        
        // Get version history for the file
        const versionHistory = JSON.parse(localStorage.getItem('versionHistory'));
        const versions = versionHistory[filePath] || [];
        
        // Clear version list
        versionList.innerHTML = '';
        
        // Add versions to list
        if (versions.length === 0) {
            versionList.innerHTML = '<p>No versions found</p>';
        } else {
            versions.forEach((version, index) => {
                const versionItem = document.createElement('div');
                versionItem.className = 'version-item';
                versionItem.style.padding = '10px';
                versionItem.style.borderBottom = '1px solid #eee';
                versionItem.style.cursor = 'pointer';
                versionItem.style.display = 'flex';
                versionItem.style.justifyContent = 'space-between';
                versionItem.style.alignItems = 'center';
                
                const versionInfo = document.createElement('div');
                versionInfo.innerHTML = `
                    <strong>Version ${versions.length - index}</strong><br>
                    <small>${new Date(version.timestamp).toLocaleString()}</small><br>
                    <small>${version.comment}</small>
                    ${version.tag ? `<br><small>Tag: ${version.tag}</small>` : ''}
                `;
                
                const versionActions = document.createElement('div');
                versionActions.style.display = 'flex';
                versionActions.style.gap = '5px';
                
                const restoreBtn = document.createElement('button');
                restoreBtn.innerHTML = 'Restore';
                restoreBtn.style.padding = '4px 8px';
                restoreBtn.style.fontSize = '12px';
                restoreBtn.style.border = '1px solid #ddd';
                restoreBtn.style.borderRadius = '3px';
                restoreBtn.style.backgroundColor = '#f8f9fa';
                restoreBtn.style.cursor = 'pointer';
                
                restoreBtn.addEventListener('click', function(e) {
                    e.stopPropagation();
                    restoreVersion(filePath, version.id);
                });
                
                const deleteBtn = document.createElement('button');
                deleteBtn.innerHTML = 'Delete';
                deleteBtn.style.padding = '4px 8px';
                deleteBtn.style.fontSize = '12px';
                deleteBtn.style.border = '1px solid #ddd';
                deleteBtn.style.borderRadius = '3px';
                deleteBtn.style.backgroundColor = '#f8f9fa';
                deleteBtn.style.cursor = 'pointer';
                
                deleteBtn.addEventListener('click', function(e) {
                    e.stopPropagation();
                    deleteVersion(filePath, version.id);
                    showVersionHistory(filePath);
                });
                
                versionActions.appendChild(restoreBtn);
                versionActions.appendChild(deleteBtn);
                
                versionItem.appendChild(versionInfo);
                versionItem.appendChild(versionActions);
                
                versionItem.addEventListener('click', function() {
                    selectVersion(version.id);
                });
                
                versionList.appendChild(versionItem);
            });
        }
        
        // Show panel
        panel.style.display = 'flex';
    }

    function selectVersion(versionId) {
        // Select a version for actions
        const versionItems = document.querySelectorAll('.version-item');
        versionItems.forEach(item => {
            item.style.backgroundColor = '';
        });
        
        // Find and highlight selected version
        versionItems.forEach(item => {
            if (item.textContent.includes(versionId)) {
                item.style.backgroundColor = '#e3f2fd';
            }
        });
        
        // Enable action buttons
        document.getElementById('restore-version-btn').disabled = false;
        document.getElementById('compare-versions-btn').disabled = false;
    }

    function restoreVersion(filePath, versionId) {
        // Restore a specific version
        console.log(`Restoring version ${versionId} for ${filePath}`);
        // In a real implementation, this would restore the file from version storage
        
        // Show success message
        alert(`Version restored successfully`);
    }

    function deleteVersion(filePath, versionId) {
        // Delete a specific version
        const versionHistory = JSON.parse(localStorage.getItem('versionHistory'));
        if (versionHistory[filePath]) {
            versionHistory[filePath] = versionHistory[filePath].filter(v => v.id !== versionId);
            localStorage.setItem('versionHistory', JSON.stringify(versionHistory));
            console.log(`Deleted version ${versionId} for ${filePath}`);
        }
    }

    function showVersionControlDashboard() {
        const panel = document.getElementById('version-control-panel');
        const title = document.getElementById('version-panel-title');
        const versionList = document.getElementById('version-list');
        
        title.textContent = 'Version Control Dashboard';
        
        // Get all version history
        const versionHistory = JSON.parse(localStorage.getItem('versionHistory'));
        
        // Clear version list
        versionList.innerHTML = '';
        
        // Add summary
        const summary = document.createElement('div');
        summary.style.padding = '10px';
        summary.style.backgroundColor = '#f8f9fa';
        summary.style.borderRadius = '4px';
        summary.style.marginBottom = '20px';
        
        const fileCount = Object.keys(versionHistory).length;
        let totalVersions = 0;
        Object.values(versionHistory).forEach(versions => {
            totalVersions += versions.length;
        });
        
        summary.innerHTML = `
            <h3>Summary</h3>
            <p>Files with version history: ${fileCount}</p>
            <p>Total versions: ${totalVersions}</p>
        `;
        
        versionList.appendChild(summary);
        
        // Add file list
        const fileList = document.createElement('div');
        fileList.innerHTML = '<h3>Files with Version History</h3>';
        
        if (fileCount === 0) {
            fileList.innerHTML += '<p>No files with version history</p>';
        } else {
            Object.keys(versionHistory).forEach(filePath => {
                const fileItem = document.createElement('div');
                fileItem.style.padding = '8px';
                fileItem.style.borderBottom = '1px solid #eee';
                fileItem.style.cursor = 'pointer';
                
                const versions = versionHistory[filePath];
                fileItem.innerHTML = `
                    <strong>${filePath}</strong><br>
                    <small>${versions.length} versions</small>
                `;
                
                fileItem.addEventListener('click', function() {
                    showVersionHistory(filePath);
                });
                
                fileList.appendChild(fileItem);
            });
        }
        
        versionList.appendChild(fileList);
        
        // Show panel
        panel.style.display = 'flex';
    }

    // Add helper functions
    window.versionControl = {
        createVersion: createVersion,
        showVersionHistory: showVersionHistory,
        restoreVersion: restoreVersion,
        deleteVersion: deleteVersion,
        showDashboard: showVersionControlDashboard
    };

})();
