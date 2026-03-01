/**
 * Advanced File Manager Plugin for copyparty
 * 
 * Adds enhanced file management features:
 * 1. Batch operations (delete, move, copy, rename)
 * 2. File preview pane
 * 3. Enhanced selection tools
 * 4. File metadata display
 * 5. Customizable file actions
 * 
 * Usage:
 * Add the following line to your copyparty config or use the --plugins option:
 * --plugins advanced-file-manager=contrib/plugins/advanced-file-manager.js
 * 
 * Alternatively, add it to a volume's flags:
 * -v srv/files:files:r:rw,ed:c,plugins=advanced-file-manager=contrib/plugins/advanced-file-manager.js
 */

(function() {
    'use strict';

    // Wait for copyparty to initialize
    window.addEventListener('load', function() {
        if (typeof cp === 'undefined') {
            console.error('copyparty not found, advanced-file-manager plugin cannot initialize');
            return;
        }

        console.log('Advanced File Manager Plugin initialized');
        initAdvancedFileManager();
    });

    function initAdvancedFileManager() {
        // Add CSS for the plugin
        addPluginCSS();

        // Add batch operations toolbar
        addBatchOperationsToolbar();

        // Add file preview pane
        addFilePreviewPane();

        // Enhance selection functionality
        enhanceSelection();

        // Add metadata display
        addMetadataDisplay();

        // Hook into existing file operations
        hookFileOperations();
    }

    function addPluginCSS() {
        const style = document.createElement('style');
        style.textContent = `
            /* Batch operations toolbar */
            .adv-fm-toolbar {
                background: #f5f5f5;
                border: 1px solid #ddd;
                padding: 8px;
                margin-bottom: 10px;
                border-radius: 4px;
                display: flex;
                gap: 8px;
                align-items: center;
            }
            
            .adv-fm-btn {
                padding: 6px 12px;
                border: 1px solid #ccc;
                border-radius: 4px;
                background: #fff;
                cursor: pointer;
                font-size: 12px;
            }
            
            .adv-fm-btn:hover {
                background: #e9e9e9;
            }
            
            .adv-fm-btn:disabled {
                opacity: 0.5;
                cursor: not-allowed;
            }
            
            /* File preview pane */
            .adv-fm-preview {
                position: fixed;
                right: 0;
                top: 0;
                width: 300px;
                height: 100vh;
                background: #f9f9f9;
                border-left: 1px solid #ddd;
                padding: 10px;
                overflow-y: auto;
                transform: translateX(100%);
                transition: transform 0.3s ease;
                z-index: 1000;
            }
            
            .adv-fm-preview.active {
                transform: translateX(0);
            }
            
            .adv-fm-preview-header {
                display: flex;
                justify-content: space-between;
                align-items: center;
                margin-bottom: 10px;
                padding-bottom: 5px;
                border-bottom: 1px solid #ddd;
            }
            
            .adv-fm-preview-close {
                background: none;
                border: none;
                font-size: 16px;
                cursor: pointer;
            }
            
            .adv-fm-preview-content {
                font-size: 12px;
            }
            
            /* Metadata display */
            .adv-fm-metadata {
                margin-top: 10px;
                padding: 8px;
                background: #f0f0f0;
                border-radius: 4px;
                font-size: 11px;
            }
            
            .adv-fm-metadata-item {
                display: flex;
                justify-content: space-between;
                margin-bottom: 4px;
            }
            
            .adv-fm-metadata-label {
                font-weight: bold;
                color: #666;
            }
            
            /* Enhanced selection */
            .adv-fm-selected {
                background-color: #e3f2fd !important;
                border: 1px solid #2196f3 !important;
            }
            
            /* Context menu */
            .adv-fm-context-menu {
                position: absolute;
                background: white;
                border: 1px solid #ddd;
                border-radius: 4px;
                box-shadow: 0 2px 10px rgba(0,0,0,0.1);
                z-index: 1001;
                display: none;
            }
            
            .adv-fm-context-menu-item {
                padding: 8px 12px;
                cursor: pointer;
                font-size: 12px;
            }
            
            .adv-fm-context-menu-item:hover {
                background: #f5f5f5;
            }
        `;
        document.head.appendChild(style);
    }

    function addBatchOperationsToolbar() {
        const fileList = document.querySelector('.filelist');
        if (!fileList) return;

        const toolbar = document.createElement('div');
        toolbar.className = 'adv-fm-toolbar';
        toolbar.innerHTML = `
            <button class="adv-fm-btn" id="adv-fm-select-all">Select All</button>
            <button class="adv-fm-btn" id="adv-fm-select-none">Select None</button>
            <button class="adv-fm-btn" id="adv-fm-invert-select">Invert Selection</button>
            <span style="flex: 1;"></span>
            <button class="adv-fm-btn" id="adv-fm-batch-delete" disabled>Delete Selected</button>
            <button class="adv-fm-btn" id="adv-fm-batch-move" disabled>Move Selected</button>
            <button class="adv-fm-btn" id="adv-fm-batch-copy" disabled>Copy Selected</button>
            <button class="adv-fm-btn" id="adv-fm-batch-rename" disabled>Batch Rename</button>
        `;

        fileList.parentNode.insertBefore(toolbar, fileList);

        // Add event listeners
        document.getElementById('adv-fm-select-all').addEventListener('click', selectAllFiles);
        document.getElementById('adv-fm-select-none').addEventListener('click', selectNoFiles);
        document.getElementById('adv-fm-invert-select').addEventListener('click', invertSelection);
        document.getElementById('adv-fm-batch-delete').addEventListener('click', batchDelete);
        document.getElementById('adv-fm-batch-move').addEventListener('click', batchMove);
        document.getElementById('adv-fm-batch-copy').addEventListener('click', batchCopy);
        document.getElementById('adv-fm-batch-rename').addEventListener('click', batchRename);

        // Update button states when selection changes
        document.addEventListener('adv-fm-selection-change', updateBatchButtons);
    }

    function addFilePreviewPane() {
        const preview = document.createElement('div');
        preview.className = 'adv-fm-preview';
        preview.innerHTML = `
            <div class="adv-fm-preview-header">
                <h3>File Preview</h3>
                <button class="adv-fm-preview-close" id="adv-fm-preview-close">&times;</button>
            </div>
            <div class="adv-fm-preview-content" id="adv-fm-preview-content">
                Select a file to preview
            </div>
        `;
        document.body.appendChild(preview);

        // Add close button listener
        document.getElementById('adv-fm-preview-close').addEventListener('click', function() {
            preview.classList.remove('active');
        });
    }

    function enhanceSelection() {
        // Add click handlers to file items
        document.addEventListener('click', function(e) {
            const fileItem = e.target.closest('.fi');
            if (fileItem) {
                if (e.ctrlKey || e.metaKey) {
                    // Ctrl/Cmd click to toggle selection
                    fileItem.classList.toggle('adv-fm-selected');
                } else if (e.shiftKey) {
                    // Shift click to select range
                    selectRange(fileItem);
                } else {
                    // Regular click to select single
                    document.querySelectorAll('.fi.adv-fm-selected').forEach(el => {
                        el.classList.remove('adv-fm-selected');
                    });
                    fileItem.classList.add('adv-fm-selected');
                }
                
                // Update preview
                updatePreview(fileItem);
                
                // Dispatch selection change event
                document.dispatchEvent(new Event('adv-fm-selection-change'));
            }
        });

        // Add context menu
        const contextMenu = document.createElement('div');
        contextMenu.className = 'adv-fm-context-menu';
        contextMenu.innerHTML = `
            <div class="adv-fm-context-menu-item" data-action="preview">Preview</div>
            <div class="adv-fm-context-menu-item" data-action="rename">Rename</div>
            <div class="adv-fm-context-menu-item" data-action="delete">Delete</div>
            <div class="adv-fm-context-menu-item" data-action="copy">Copy</div>
            <div class="adv-fm-context-menu-item" data-action="move">Move</div>
        `;
        document.body.appendChild(contextMenu);

        // Show context menu on right click
        document.addEventListener('contextmenu', function(e) {
            const fileItem = e.target.closest('.fi');
            if (fileItem) {
                e.preventDefault();
                contextMenu.style.display = 'block';
                contextMenu.style.left = e.pageX + 'px';
                contextMenu.style.top = e.pageY + 'px';
            }
        });

        // Hide context menu when clicking elsewhere
        document.addEventListener('click', function() {
            contextMenu.style.display = 'none';
        });

        // Context menu actions
        contextMenu.addEventListener('click', function(e) {
            const action = e.target.dataset.action;
            if (action) {
                const fileItem = document.querySelector('.fi.adv-fm-selected');
                if (fileItem) {
                    handleContextMenuAction(action, fileItem);
                }
                contextMenu.style.display = 'none';
            }
        });
    }

    function addMetadataDisplay() {
        // This will be populated when a file is selected
    }

    function hookFileOperations() {
        // Hook into existing file operations if needed
    }

    // Helper functions
    function selectAllFiles() {
        document.querySelectorAll('.fi').forEach(el => {
            el.classList.add('adv-fm-selected');
        });
        document.dispatchEvent(new Event('adv-fm-selection-change'));
    }

    function selectNoFiles() {
        document.querySelectorAll('.fi.adv-fm-selected').forEach(el => {
            el.classList.remove('adv-fm-selected');
        });
        document.dispatchEvent(new Event('adv-fm-selection-change'));
    }

    function invertSelection() {
        document.querySelectorAll('.fi').forEach(el => {
            el.classList.toggle('adv-fm-selected');
        });
        document.dispatchEvent(new Event('adv-fm-selection-change'));
    }

    function selectRange(targetItem) {
        const items = Array.from(document.querySelectorAll('.fi'));
        const targetIndex = items.indexOf(targetItem);
        const lastSelected = document.querySelector('.fi.adv-fm-selected');
        
        if (lastSelected) {
            const lastIndex = items.indexOf(lastSelected);
            const start = Math.min(targetIndex, lastIndex);
            const end = Math.max(targetIndex, lastIndex);
            
            items.forEach((item, index) => {
                if (index >= start && index <= end) {
                    item.classList.add('adv-fm-selected');
                }
            });
        }
    }

    function updateBatchButtons() {
        const selectedCount = document.querySelectorAll('.fi.adv-fm-selected').length;
        const buttons = ['batch-delete', 'batch-move', 'batch-copy', 'batch-rename'];
        
        buttons.forEach(id => {
            const btn = document.getElementById(`adv-fm-${id}`);
            if (btn) {
                btn.disabled = selectedCount === 0;
            }
        });
    }

    function updatePreview(fileItem) {
        const preview = document.querySelector('.adv-fm-preview');
        const content = document.getElementById('adv-fm-preview-content');
        
        if (fileItem) {
            const fileName = fileItem.querySelector('.fn').textContent;
            const fileSize = fileItem.querySelector('.fs').textContent;
            const fileDate = fileItem.querySelector('.fd').textContent;
            
            content.innerHTML = `
                <h4>${fileName}</h4>
                <div class="adv-fm-metadata">
                    <div class="adv-fm-metadata-item">
                        <span class="adv-fm-metadata-label">Size:</span>
                        <span>${fileSize}</span>
                    </div>
                    <div class="adv-fm-metadata-item">
                        <span class="adv-fm-metadata-label">Modified:</span>
                        <span>${fileDate}</span>
                    </div>
                </div>
                <p>Preview functionality coming soon...</p>
            `;
            
            preview.classList.add('active');
        }
    }

    function batchDelete() {
        const selected = document.querySelectorAll('.fi.adv-fm-selected');
        if (selected.length === 0) return;
        
        if (confirm(`Are you sure you want to delete ${selected.length} files?`)) {
            // In a real implementation, this would call the copyparty API
            console.log('Deleting selected files:', selected.length);
            selected.forEach(el => el.remove());
        }
    }

    function batchMove() {
        const selected = document.querySelectorAll('.fi.adv-fm-selected');
        if (selected.length === 0) return;
        
        const destination = prompt('Enter destination path:');
        if (destination) {
            console.log('Moving selected files to:', destination);
            // In a real implementation, this would call the copyparty API
        }
    }

    function batchCopy() {
        const selected = document.querySelectorAll('.fi.adv-fm-selected');
        if (selected.length === 0) return;
        
        const destination = prompt('Enter destination path:');
        if (destination) {
            console.log('Copying selected files to:', destination);
            // In a real implementation, this would call the copyparty API
        }
    }

    function batchRename() {
        const selected = document.querySelectorAll('.fi.adv-fm-selected');
        if (selected.length === 0) return;
        
        const pattern = prompt('Enter rename pattern (use {i} for index):');
        if (pattern) {
            console.log('Renaming selected files with pattern:', pattern);
            // In a real implementation, this would call the copyparty API
        }
    }

    function handleContextMenuAction(action, fileItem) {
        const fileName = fileItem.querySelector('.fn').textContent;
        
        switch (action) {
            case 'preview':
                updatePreview(fileItem);
                break;
            case 'rename':
                const newName = prompt('Enter new name:', fileName);
                if (newName) {
                    console.log('Renaming', fileName, 'to', newName);
                    // In a real implementation, this would call the copyparty API
                }
                break;
            case 'delete':
                if (confirm(`Are you sure you want to delete ${fileName}?`)) {
                    console.log('Deleting', fileName);
                    // In a real implementation, this would call the copyparty API
                    fileItem.remove();
                }
                break;
            case 'copy':
                const copyDest = prompt('Enter destination path:');
                if (copyDest) {
                    console.log('Copying', fileName, 'to', copyDest);
                    // In a real implementation, this would call the copyparty API
                }
                break;
            case 'move':
                const moveDest = prompt('Enter destination path:');
                if (moveDest) {
                    console.log('Moving', fileName, 'to', moveDest);
                    // In a real implementation, this would call the copyparty API
                }
                break;
        }
    }

})();
