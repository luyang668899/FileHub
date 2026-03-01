/**
 * Dark Mode Enhancer Plugin for copyparty
 * 
 * Enhances the dark mode experience with:
 * 1. Automatic system theme detection
 * 2. Manual theme toggle
 * 3. Improved contrast and readability
 * 4. Customizable theme colors
 * 5. Theme persistence
 * 
 * Usage:
 * Add the following line to your copyparty config or use the --plugins option:
 * --plugins dark-mode-enhancer=contrib/plugins/dark-mode-enhancer.js
 * 
 * Alternatively, add it to a volume's flags:
 * -v srv/files:files:r:rw,ed:c,plugins=dark-mode-enhancer=contrib/plugins/dark-mode-enhancer.js
 */

(function() {
    'use strict';

    // Wait for copyparty to initialize
    window.addEventListener('load', function() {
        if (typeof cp === 'undefined') {
            console.error('copyparty not found, dark-mode-enhancer plugin cannot initialize');
            return;
        }

        console.log('Dark Mode Enhancer Plugin initialized');
        initDarkModeEnhancer();
    });

    function initDarkModeEnhancer() {
        // Add CSS for the plugin
        addPluginCSS();

        // Add theme toggle button
        addThemeToggle();

        // Initialize theme based on system preference or saved setting
        initializeTheme();

        // Listen for system theme changes
        listenForSystemThemeChanges();

        // Enhance existing dark mode
        enhanceDarkMode();
    }

    function addPluginCSS() {
        const style = document.createElement('style');
        style.textContent = `
            /* Dark mode variables */
            :root {
                /* Light mode defaults */
                --bg-primary: #ffffff;
                --bg-secondary: #f5f5f5;
                --bg-tertiary: #e9e9e9;
                --text-primary: #333333;
                --text-secondary: #666666;
                --border-color: #dddddd;
                --accent-color: #007bff;
                --hover-color: #f0f0f0;
                --success-color: #28a745;
                --warning-color: #ffc107;
                --danger-color: #dc3545;
            }
            
            /* Dark mode overrides */
            body.dark-mode {
                --bg-primary: #121212;
                --bg-secondary: #1e1e1e;
                --bg-tertiary: #2d2d2d;
                --text-primary: #e0e0e0;
                --text-secondary: #b0b0b0;
                --border-color: #3d3d3d;
                --accent-color: #64b5f6;
                --hover-color: #2a2a2a;
                --success-color: #4caf50;
                --warning-color: #ffb300;
                --danger-color: #f44336;
            }
            
            /* Apply variables to existing elements */
            body {
                background-color: var(--bg-primary);
                color: var(--text-primary);
                transition: background-color 0.3s ease, color 0.3s ease;
            }
            
            .filelist, .navpane, .topbar {
                background-color: var(--bg-secondary);
                border-color: var(--border-color);
            }
            
            .fi:hover, .btn:hover {
                background-color: var(--hover-color);
            }
            
            .btn {
                background-color: var(--bg-tertiary);
                color: var(--text-primary);
                border-color: var(--border-color);
            }
            
            a {
                color: var(--accent-color);
            }
            
            a:hover {
                color: var(--accent-color);
                opacity: 0.8;
            }
            
            /* Theme toggle button */
            .theme-toggle {
                position: fixed;
                bottom: 20px;
                right: 20px;
                width: 50px;
                height: 50px;
                border-radius: 50%;
                background-color: var(--bg-secondary);
                border: 1px solid var(--border-color);
                display: flex;
                align-items: center;
                justify-content: center;
                cursor: pointer;
                z-index: 1000;
                box-shadow: 0 2px 10px rgba(0,0,0,0.1);
                transition: all 0.3s ease;
            }
            
            .theme-toggle:hover {
                transform: scale(1.1);
                box-shadow: 0 4px 15px rgba(0,0,0,0.2);
            }
            
            .theme-toggle i {
                font-size: 20px;
            }
            
            /* Custom scrollbar for dark mode */
            body.dark-mode ::-webkit-scrollbar {
                width: 8px;
                height: 8px;
            }
            
            body.dark-mode ::-webkit-scrollbar-track {
                background: var(--bg-secondary);
            }
            
            body.dark-mode ::-webkit-scrollbar-thumb {
                background: var(--bg-tertiary);
                border-radius: 4px;
            }
            
            body.dark-mode ::-webkit-scrollbar-thumb:hover {
                background: #444;
            }
            
            /* Improved contrast for form elements */
            input, textarea, select {
                background-color: var(--bg-tertiary);
                color: var(--text-primary);
                border-color: var(--border-color);
            }
            
            /* Improved readability for code blocks */
            pre, code {
                background-color: var(--bg-tertiary);
                color: var(--text-primary);
                border-color: var(--border-color);
            }
            
            /* Enhanced hover effects */
            .fi, .btn, a {
                transition: all 0.2s ease;
            }
        `;
        document.head.appendChild(style);
    }

    function addThemeToggle() {
        const toggle = document.createElement('div');
        toggle.className = 'theme-toggle';
        toggle.innerHTML = '<i class="fas fa-moon"></i>';
        toggle.title = 'Toggle dark mode';
        document.body.appendChild(toggle);

        // Add click event listener
        toggle.addEventListener('click', function() {
            toggleTheme();
        });
    }

    function initializeTheme() {
        // Check for saved theme preference
        const savedTheme = localStorage.getItem('copyparty-theme');
        
        if (savedTheme) {
            // Use saved theme
            if (savedTheme === 'dark') {
                enableDarkMode();
            } else {
                disableDarkMode();
            }
        } else {
            // Check system preference
            if (window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches) {
                enableDarkMode();
            } else {
                disableDarkMode();
            }
        }
    }

    function listenForSystemThemeChanges() {
        if (window.matchMedia) {
            window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', function(e) {
                if (!localStorage.getItem('copyparty-theme')) {
                    // Only follow system preference if no user preference is saved
                    if (e.matches) {
                        enableDarkMode();
                    } else {
                        disableDarkMode();
                    }
                }
            });
        }
    }

    function toggleTheme() {
        if (document.body.classList.contains('dark-mode')) {
            disableDarkMode();
        } else {
            enableDarkMode();
        }
    }

    function enableDarkMode() {
        document.body.classList.add('dark-mode');
        localStorage.setItem('copyparty-theme', 'dark');
        updateToggleIcon();
    }

    function disableDarkMode() {
        document.body.classList.remove('dark-mode');
        localStorage.setItem('copyparty-theme', 'light');
        updateToggleIcon();
    }

    function updateToggleIcon() {
        const toggle = document.querySelector('.theme-toggle');
        if (toggle) {
            if (document.body.classList.contains('dark-mode')) {
                toggle.innerHTML = '<i class="fas fa-sun"></i>';
                toggle.title = 'Switch to light mode';
            } else {
                toggle.innerHTML = '<i class="fas fa-moon"></i>';
                toggle.title = 'Switch to dark mode';
            }
        }
    }

    function enhanceDarkMode() {
        // Add any additional dark mode enhancements here
        // For example, adjusting specific elements that need special treatment
        console.log('Dark mode enhancements applied');
    }

})();
