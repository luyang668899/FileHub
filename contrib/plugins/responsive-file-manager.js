/*
Responsive File Manager Plugin for copyparty

Features:
- Adaptive layout, adjusting interface based on screen size
- Touch-friendly interface elements
- Optimized operation flow for mobile devices
- Responsive file preview

Usage:
1. Place this file in contrib/plugins/
2. Add to copyparty command line: --css="contrib/plugins/responsive-file-manager.js"

*/

(function() {
    'use strict';

    // Wait for DOM to be ready
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', initResponsiveFileManager);
    } else {
        initResponsiveFileManager();
    }

    function initResponsiveFileManager() {
        // Add responsive styles
        addResponsiveStyles();
        
        // Initialize touch event handlers
        initTouchEvents();
        
        // Optimize mobile layout
        optimizeMobileLayout();
        
        // Add responsive file preview
        initResponsivePreview();
        
        // Handle window resize
        window.addEventListener('resize', handleResize);
        
        console.log('Responsive File Manager plugin initialized');
    }

    function addResponsiveStyles() {
        const style = document.createElement('style');
        style.textContent = `
            /* Responsive layout */
            @media (max-width: 768px) {
                /* Adjust main container */
                body {
                    font-size: 14px;
                }
                
                /* Adjust file grid */
                .filegrid {
                    grid-template-columns: repeat(auto-fill, minmax(120px, 1fr));
                    gap: 8px;
                }
                
                /* Adjust file info */
                .fileinfo {
                    font-size: 12px;
                    padding: 4px;
                }
                
                /* Touch-friendly buttons */
                button, .btn, .filegrid > div {
                    min-height: 44px;
                    min-width: 44px;
                    touch-action: manipulation;
                }
                
                /* Adjust navigation */
                .navbar {
                    flex-wrap: wrap;
                }
                
                /* Hide desktop-only elements */
                .desktop-only {
                    display: none !important;
                }
                
                /* Show mobile-only elements */
                .mobile-only {
                    display: block !important;
                }
            }
            
            @media (min-width: 769px) {
                /* Hide mobile-only elements */
                .mobile-only {
                    display: none !important;
                }
            }
            
            /* Touch-friendly elements */
            .touch-friendly {
                touch-action: manipulation;
                -webkit-tap-highlight-color: transparent;
            }
            
            /* Responsive preview */
            .responsive-preview {
                max-width: 100%;
                height: auto;
                object-fit: contain;
            }
            
            /* Mobile-optimized upload button */
            .mobile-upload-btn {
                position: fixed;
                bottom: 20px;
                right: 20px;
                width: 60px;
                height: 60px;
                border-radius: 50%;
                background-color: #007bff;
                color: white;
                display: flex;
                align-items: center;
                justify-content: center;
                font-size: 24px;
                box-shadow: 0 2px 10px rgba(0,0,0,0.2);
                z-index: 1000;
                touch-action: manipulation;
            }
            
            /* Mobile navigation */
            .mobile-nav {
                position: fixed;
                bottom: 0;
                left: 0;
                right: 0;
                background-color: white;
                border-top: 1px solid #ddd;
                display: flex;
                justify-content: space-around;
                padding: 10px 0;
                z-index: 999;
            }
            
            .mobile-nav-item {
                display: flex;
                flex-direction: column;
                align-items: center;
                touch-action: manipulation;
            }
            
            .mobile-nav-icon {
                font-size: 20px;
                margin-bottom: 4px;
            }
            
            .mobile-nav-label {
                font-size: 12px;
            }
        `;
        document.head.appendChild(style);
    }

    function initTouchEvents() {
        // Add touch event listeners to file items
        const fileItems = document.querySelectorAll('.filegrid > div');
        fileItems.forEach(item => {
            item.classList.add('touch-friendly');
            
            // Add touchstart event for better mobile responsiveness
            item.addEventListener('touchstart', function(e) {
                this.style.transform = 'scale(0.95)';
            });
            
            item.addEventListener('touchend', function(e) {
                this.style.transform = 'scale(1)';
            });
            
            // Add double-tap support for opening files
            let lastTap = 0;
            item.addEventListener('touchstart', function(e) {
                const currentTime = new Date().getTime();
                const tapLength = currentTime - lastTap;
                
                if (tapLength < 300 && tapLength > 0) {
                    // Double tap detected, open file
                    const link = this.querySelector('a');
                    if (link) {
                        link.click();
                    }
                }
                
                lastTap = currentTime;
            });
        });
        
        // Add touch events to buttons
        const buttons = document.querySelectorAll('button, .btn');
        buttons.forEach(button => {
            button.classList.add('touch-friendly');
        });
    }

    function optimizeMobileLayout() {
        // Add mobile upload button if not exists
        if (!document.querySelector('.mobile-upload-btn')) {
            const uploadBtn = document.createElement('div');
            uploadBtn.className = 'mobile-upload-btn mobile-only';
            uploadBtn.innerHTML = '+';
            uploadBtn.title = 'Upload files';
            
            // Find upload form
            const uploadForm = document.querySelector('form[action*="upload"]');
            if (uploadForm) {
                uploadBtn.addEventListener('click', function() {
                    const fileInput = uploadForm.querySelector('input[type="file"]');
                    if (fileInput) {
                        fileInput.click();
                    }
                });
                
                document.body.appendChild(uploadBtn);
            }
        }
        
        // Add mobile navigation if not exists
        if (!document.querySelector('.mobile-nav')) {
            const mobileNav = document.createElement('div');
            mobileNav.className = 'mobile-nav mobile-only';
            
            // Add navigation items
            const navItems = [
                { icon: '📁', label: 'Files', action: function() { location.reload(); } },
                { icon: '⬆️', label: 'Upload', action: function() { 
                    const fileInput = document.querySelector('input[type="file"]');
                    if (fileInput) fileInput.click();
                } },
                { icon: '🔍', label: 'Search', action: function() { 
                    const searchInput = document.querySelector('input[type="search"]');
                    if (searchInput) searchInput.focus();
                } }
            ];
            
            navItems.forEach(item => {
                const navItem = document.createElement('div');
                navItem.className = 'mobile-nav-item';
                navItem.innerHTML = `
                    <div class="mobile-nav-icon">${item.icon}</div>
                    <div class="mobile-nav-label">${item.label}</div>
                `;
                navItem.addEventListener('click', item.action);
                mobileNav.appendChild(navItem);
            });
            
            document.body.appendChild(mobileNav);
        }
        
        // Adjust body padding for mobile nav
        const adjustBodyPadding = () => {
            const mobileNav = document.querySelector('.mobile-nav');
            if (mobileNav) {
                document.body.style.paddingBottom = `${mobileNav.offsetHeight + 10}px`;
            }
        };
        
        adjustBodyPadding();
        window.addEventListener('resize', adjustBodyPadding);
    }

    function initResponsivePreview() {
        // Find all preview elements and make them responsive
        const previews = document.querySelectorAll('img, video, audio');
        previews.forEach(preview => {
            preview.classList.add('responsive-preview');
        });
        
        // Handle file preview modal
        const modal = document.querySelector('.modal');
        if (modal) {
            modal.style.maxWidth = '90vw';
            modal.style.maxHeight = '90vh';
        }
    }

    function handleResize() {
        // Adjust layout on window resize
        optimizeMobileLayout();
        initResponsivePreview();
    }

    // Add helper functions for touch devices
    window.isTouchDevice = function() {
        return 'ontouchstart' in window || navigator.maxTouchPoints > 0 || navigator.msMaxTouchPoints > 0;
    };

    // Add debounce function for resize events
    function debounce(func, wait) {
        let timeout;
        return function executedFunction(...args) {
            const later = () => {
                clearTimeout(timeout);
                func(...args);
            };
            clearTimeout(timeout);
            timeout = setTimeout(later, wait);
        };
    }

    // Replace resize handler with debounced version
    window.addEventListener('resize', debounce(handleResize, 250));

})();
