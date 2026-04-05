/**
 * WebSocket client for real-time progress streaming.
 */

class WSClient {
    constructor() {
        this.ws = null;
        this.reconnectAttempts = 0;
        this.maxReconnect = 10;
        this.reconnectDelay = 2000;
        this.listeners = {};
        this.pingInterval = null;
    }

    connect() {
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const url = `${protocol}//${window.location.host}/ws`;

        try {
            this.ws = new WebSocket(url);

            this.ws.onopen = () => {
                console.log('[WS] Connected');
                this.reconnectAttempts = 0;
                this._updateStatus(true);
                this._startPing();
                this._emit('connected');
            };

            this.ws.onmessage = (event) => {
                try {
                    const data = JSON.parse(event.data);
                    this._emit(data.type, data.data);
                } catch {
                    // Ignore non-JSON (e.g. pong)
                }
            };

            this.ws.onclose = () => {
                console.log('[WS] Disconnected');
                this._updateStatus(false);
                this._stopPing();
                this._reconnect();
            };

            this.ws.onerror = (err) => {
                console.error('[WS] Error:', err);
            };
        } catch (e) {
            console.error('[WS] Connection failed:', e);
            this._reconnect();
        }
    }

    on(event, callback) {
        if (!this.listeners[event]) this.listeners[event] = [];
        this.listeners[event].push(callback);
    }

    _emit(event, data) {
        if (this.listeners[event]) {
            this.listeners[event].forEach(cb => cb(data));
        }
    }

    _updateStatus(connected) {
        const dot = document.querySelector('.status-dot');
        const text = document.querySelector('.status-text');
        if (dot && text) {
            if (connected) {
                dot.className = 'status-dot status-dot--connected';
                text.textContent = 'Connected';
            } else {
                dot.className = 'status-dot status-dot--disconnected';
                text.textContent = 'Disconnected';
            }
        }
    }

    _startPing() {
        this._stopPing();
        this.pingInterval = setInterval(() => {
            if (this.ws && this.ws.readyState === WebSocket.OPEN) {
                this.ws.send('ping');
            }
        }, 15000);
    }

    _stopPing() {
        if (this.pingInterval) {
            clearInterval(this.pingInterval);
            this.pingInterval = null;
        }
    }

    _reconnect() {
        if (this.reconnectAttempts >= this.maxReconnect) {
            console.log('[WS] Max reconnect attempts reached');
            return;
        }
        this.reconnectAttempts++;
        const delay = this.reconnectDelay * Math.min(this.reconnectAttempts, 5);
        console.log(`[WS] Reconnecting in ${delay}ms (attempt ${this.reconnectAttempts})`);
        setTimeout(() => this.connect(), delay);
    }
}

// Global instance
window.wsClient = new WSClient();
