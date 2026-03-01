#!/usr/bin/env python3

import json
import sys
import os
import time
import threading
import asyncio
import websockets


_ = r"""
WebSockets enhancer handler for copyparty

usage as global config:
    --handlers websocket-enhancer=bin/handlers/websocket-enhancer.py

usage as a volflag (per-volume config):
    -v srv/files:files:r:rw,ed:c,handlers=websocket-enhancer=bin/handlers/websocket-enhancer.py
                           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

This handler provides:
1. Real-time file upload progress
2. Real-time notifications
3. Real-time server status updates
4. Real-time collaboration features

Requirements:
- websockets library: pip install websockets
"""

# WebSocket server configuration
WS_PORT = 8765
WS_HOST = "0.0.0.0"

# Connected clients
clients = set()

# Event queue
event_queue = []

# Lock for thread safety
clients_lock = threading.Lock()
event_lock = threading.Lock()

# Start WebSocket server
def start_websocket_server():
    """Start WebSocket server in a separate thread"""
    def run_server():
        asyncio.set_event_loop(asyncio.new_event_loop())
        loop = asyncio.get_event_loop()
        loop.run_until_complete(
            websockets.serve(handle_websocket, WS_HOST, WS_PORT)
        )
        loop.run_forever()
    
    thread = threading.Thread(target=run_server, daemon=True)
    thread.start()
    print(f"WebSocket server started on ws://{WS_HOST}:{WS_PORT}", file=sys.stderr)

# Handle WebSocket connections
async def handle_websocket(websocket, path):
    """Handle WebSocket connection"""
    # Add client to set
    with clients_lock:
        clients.add(websocket)
    
    try:
        # Send welcome message
        await websocket.send(json.dumps({
            "type": "welcome",
            "message": "Connected to Copyparty WebSocket server"
        }))
        
        # Handle messages from client
        async for message in websocket:
            try:
                data = json.loads(message)
                await handle_client_message(websocket, data)
            except json.JSONDecodeError:
                await websocket.send(json.dumps({
                    "type": "error",
                    "message": "Invalid JSON"
                }))
    except websockets.exceptions.ConnectionClosed:
        pass
    finally:
        # Remove client from set
        with clients_lock:
            clients.remove(websocket)

# Handle client messages
async def handle_client_message(websocket, data):
    """Handle message from client"""
    message_type = data.get("type")
    
    if message_type == "ping":
        await websocket.send(json.dumps({
            "type": "pong",
            "timestamp": time.time()
        }))
    
    elif message_type == "subscribe":
        # Subscribe to events
        await websocket.send(json.dumps({
            "type": "subscribed",
            "events": data.get("events", [])
        }))

# Broadcast message to all clients
def broadcast_message(message):
    """Broadcast message to all connected clients"""
    async def send_to_clients():
        with clients_lock:
            for client in clients:
                try:
                    await client.send(json.dumps(message))
                except websockets.exceptions.ConnectionClosed:
                    pass
    
    # Run in asyncio event loop
    loop = asyncio.new_event_loop()
    loop.run_until_complete(send_to_clients())
    loop.close()

# Add event to queue
def add_event(event_type, data):
    """Add event to queue"""
    event = {
        "type": event_type,
        "data": data,
        "timestamp": time.time()
    }
    
    with event_lock:
        event_queue.append(event)
    
    # Broadcast event
    broadcast_message(event)

# Process upload progress
def process_upload_progress(upload_id, progress, total):
    """Process upload progress"""
    add_event("upload_progress", {
        "upload_id": upload_id,
        "progress": progress,
        "total": total,
        "percentage": int((progress / total) * 100) if total > 0 else 0
    })

# Process file uploaded
def process_file_uploaded(filename, size, user, ip):
    """Process file uploaded event"""
    add_event("file_uploaded", {
        "filename": filename,
        "size": size,
        "user": user,
        "ip": ip
    })

# Process server status
def process_server_status():
    """Process server status update"""
    # Get system stats
    try:
        import psutil
        cpu = psutil.cpu_percent()
        memory = psutil.virtual_memory().percent
        disk = psutil.disk_usage('/').percent
    except ImportError:
        cpu = 0
        memory = 0
        disk = 0
    
    add_event("server_status", {
        "cpu": cpu,
        "memory": memory,
        "disk": disk,
        "timestamp": time.time()
    })

# Generate WebSocket client script
def generate_websocket_client():
    """Generate WebSocket client script"""
    script = '''
    // WebSocket client for copyparty
    class CopypartyWebSocket {
        constructor() {
            this.ws = null;
            this.connected = false;
            this.eventHandlers = {};
            this.reconnectAttempts = 0;
            this.maxReconnectAttempts = 5;
            this.reconnectDelay = 1000;
        }
        
        connect() {
            const wsUrl = `ws://${window.location.hostname}:8765`;
            this.ws = new WebSocket(wsUrl);
            
            this.ws.onopen = () => {
                console.log('WebSocket connected');
                this.connected = true;
                this.reconnectAttempts = 0;
                this.emit('connected');
            };
            
            this.ws.onmessage = (event) => {
                try {
                    const data = JSON.parse(event.data);
                    this.handleMessage(data);
                } catch (error) {
                    console.error('Error parsing WebSocket message:', error);
                }
            };
            
            this.ws.onclose = () => {
                console.log('WebSocket disconnected');
                this.connected = false;
                this.emit('disconnected');
                this.attemptReconnect();
            };
            
            this.ws.onerror = (error) => {
                console.error('WebSocket error:', error);
                this.emit('error', error);
            };
        }
        
        attemptReconnect() {
            if (this.reconnectAttempts < this.maxReconnectAttempts) {
                this.reconnectAttempts++;
                console.log(`Attempting to reconnect... (${this.reconnectAttempts}/${this.maxReconnectAttempts})`);
                setTimeout(() => this.connect(), this.reconnectDelay * this.reconnectAttempts);
            } else {
                console.error('Max reconnect attempts reached');
                this.emit('reconnect_failed');
            }
        }
        
        handleMessage(data) {
            const eventType = data.type;
            if (this.eventHandlers[eventType]) {
                this.eventHandlers[eventType].forEach(handler => {
                    try {
                        handler(data);
                    } catch (error) {
                        console.error(`Error in event handler for ${eventType}:`, error);
                    }
                });
            }
        }
        
        on(eventType, handler) {
            if (!this.eventHandlers[eventType]) {
                this.eventHandlers[eventType] = [];
            }
            this.eventHandlers[eventType].push(handler);
        }
        
        off(eventType, handler) {
            if (this.eventHandlers[eventType]) {
                this.eventHandlers[eventType] = this.eventHandlers[eventType].filter(h => h !== handler);
            }
        }
        
        emit(eventType, data) {
            if (this.eventHandlers[eventType]) {
                this.eventHandlers[eventType].forEach(handler => {
                    try {
                        handler(data);
                    } catch (error) {
                        console.error(`Error in event handler for ${eventType}:`, error);
                    }
                });
            }
        }
        
        send(message) {
            if (this.connected && this.ws) {
                this.ws.send(JSON.stringify(message));
                return true;
            }
            return false;
        }
        
        subscribe(events) {
            this.send({ type: 'subscribe', events: events });
        }
        
        ping() {
            this.send({ type: 'ping' });
        }
    }
    
    // Initialize WebSocket client
    window.cppWebSocket = new CopypartyWebSocket();
    window.cppWebSocket.connect();
    
    // Example usage
    window.cppWebSocket.on('upload_progress', (data) => {
        console.log('Upload progress:', data);
        // Update progress bar
        const progressBar = document.getElementById('upload-progress');
        if (progressBar) {
            progressBar.style.width = `${data.percentage}%`;
            progressBar.textContent = `${data.percentage}%`;
        }
    });
    
    window.cppWebSocket.on('file_uploaded', (data) => {
        console.log('File uploaded:', data);
        // Show notification
        if (Notification.permission === 'granted') {
            new Notification('File Uploaded', {
                body: `${data.filename} (${(data.size / 1024 / 1024).toFixed(2)} MB)`,
                icon: '/copyparty.gif'
            });
        }
    });
    
    window.cppWebSocket.on('server_status', (data) => {
        console.log('Server status:', data);
        // Update server status display
        const statusElement = document.getElementById('server-status');
        if (statusElement) {
            statusElement.innerHTML = `
                CPU: ${data.cpu.toFixed(1)}% | 
                Memory: ${data.memory.toFixed(1)}% | 
                Disk: ${data.disk.toFixed(1)}%
            `;
        }
    });
    '''
    return script

# Generate WebSocket client HTML
def generate_websocket_client_html():
    """Generate WebSocket client HTML"""
    html = f'''
    <!DOCTYPE html>
    <html>
    <head>
        <title>WebSocket Test</title>
        <style>
            body {{
                font-family: Arial, sans-serif;
                margin: 20px;
                background-color: #f5f5f5;
            }}
            .container {{
                max-width: 800px;
                margin: 0 auto;
                background-color: white;
                padding: 20px;
                border-radius: 8px;
                box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            }}
            h1, h2 {{ 
                color: #333;
            }}
            .status {{ 
                background-color: #f9f9f9;
                padding: 15px;
                border-radius: 4px;
                margin: 20px 0;
            }}
            .progress-container {{ 
                width: 100%;
                height: 20px;
                background-color: #f0f0f0;
                border-radius: 10px;
                margin: 10px 0;
            }}
            .progress-bar {{ 
                height: 100%;
                background-color: #4CAF50;
                border-radius: 10px;
                text-align: center;
                line-height: 20px;
                color: white;
                width: 0%;
            }}
            .notification {{ 
                background-color: #e3f2fd;
                border-left: 4px solid #2196F3;
                padding: 10px;
                margin: 10px 0;
                border-radius: 4px;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <h1>WebSocket Test</h1>
            
            <div class="status">
                <h2>Connection Status</h2>
                <p id="connection-status">Connecting...</p>
            </div>
            
            <div class="status">
                <h2>Server Status</h2>
                <p id="server-status">Loading...</p>
            </div>
            
            <div class="status">
                <h2>Upload Progress</h2>
                <div class="progress-container">
                    <div class="progress-bar" id="upload-progress">0%</div>
                </div>
            </div>
            
            <div class="status">
                <h2>Notifications</h2>
                <div id="notifications"></div>
            </div>
        </div>
        
        <script>
            {generate_websocket_client()}
            
            // Update connection status
            window.cppWebSocket.on('connected', () => {
                document.getElementById('connection-status').textContent = 'Connected';
            });
            
            window.cppWebSocket.on('disconnected', () => {
                document.getElementById('connection-status').textContent = 'Disconnected';
            });
            
            window.cppWebSocket.on('reconnect_failed', () => {
                document.getElementById('connection-status').textContent = 'Reconnect failed';
            });
            
            // Add notification
            window.cppWebSocket.on('file_uploaded', (data) => {
                const notifications = document.getElementById('notifications');
                const notification = document.createElement('div');
                notification.className = 'notification';
                notification.textContent = `File uploaded: ${data.filename} (${(data.size / 1024 / 1024).toFixed(2)} MB)`;
                notifications.appendChild(notification);
                
                // Remove after 5 seconds
                setTimeout(() => {
                    notification.remove();
                }, 5000);
            });
        </script>
    </body>
    </html>
    '''
    return html

# Main handler function
def main():
    # Start WebSocket server
    start_websocket_server()
    
    # Read request information from copyparty
    inf = json.loads(sys.argv[1])
    path = inf.get("path", "")
    method = inf.get("method", "GET")
    
    # Handle WebSocket test page
    if path == "/websocket-test":
        html = generate_websocket_client_html()
        response = {
            "status": 200,
            "headers": {
                "Content-Type": "text/html"
            },
            "body": html
        }
        print(json.dumps(response))
        return
    
    # Handle WebSocket client script
    if path == "/websocket-client.js":
        script = generate_websocket_client()
        response = {
            "status": 200,
            "headers": {
                "Content-Type": "application/javascript"
            },
            "body": script
        }
        print(json.dumps(response))
        return
    
    # Process upload progress
    if method == "POST" and path.endswith("?upload"):
        # Extract upload info
        upload_id = inf.get("upload_id", "")
        progress = inf.get("progress", 0)
        total = inf.get("total", 0)
        
        if upload_id and total > 0:
            process_upload_progress(upload_id, progress, total)
    
    # Process file uploaded
    if method == "POST" and path.endswith("?upload") and inf.get("complete", False):
        # Extract file info
        filename = inf.get("filename", "")
        size = inf.get("size", 0)
        user = inf.get("user", "anonymous")
        ip = inf.get("ip", "")
        
        if filename:
            process_file_uploaded(filename, size, user, ip)
    
    # Process server status (every 10 seconds)
    if method == "GET" and path == "/":
        # Check if it's time to update server status
        if int(time.time()) % 10 == 0:
            process_server_status()
    
    # Return empty response for other requests
    print(json.dumps({}))


if __name__ == "__main__":
    main()
