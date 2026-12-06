/**
 * Cliente del API Gateway.
 *
 * El frontend corre en su propio contenedor (nginx, puerto 8080) y llama
 * SIEMPRE al API Gateway (puerto 8000). Ese salto es el que se ve en la
 * pestaña Network del navegador: http://localhost:8000/api/...
 */
window.FrioApi = (() => {
    // Si se abre como http://127.0.0.1:8080 usa 127.0.0.1:8000 (mismo host, cookie SameSite).
    const host = window.location.hostname || 'localhost';
    const BASE_URL = window.FRIO_API_BASE || `http://${host}:8000`;

    async function request(path, options = {}) {
        const response = await fetch(`${BASE_URL}${path}`, {
            credentials: 'include', // envia la cookie HttpOnly session_token
            headers: { 'Content-Type': 'application/json' },
            ...options,
        });

        let data = {};
        try {
            data = await response.json();
        } catch (_) {
            data = {};
        }

        if (!response.ok) {
            const error = new Error(data.detail || `HTTP ${response.status}`);
            error.status = response.status;
            throw error;
        }
        return data;
    }

    return {
        baseUrl: BASE_URL,
        login: (username, password) =>
            request('/auth/login', {
                method: 'POST',
                body: JSON.stringify({ username, password }),
            }),
        me: () => request('/auth/me'),
        products: () => request('/api/products'),
        logout: () => request('/auth/logout', { method: 'POST' }),
        getProduct: (id) => request(`/api/products/${encodeURIComponent(id)}`),
        createOrder: (items) =>
            request('/api/orders', {
                method: 'POST',
                body: JSON.stringify({ items }),
            }),
        payOrder: (orderId) =>
            request(`/api/payments/${encodeURIComponent(orderId)}`, { method: 'POST' }),
    };
})();
