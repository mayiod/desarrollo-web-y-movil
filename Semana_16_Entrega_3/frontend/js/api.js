/**
 * Cliente del API Gateway (http://localhost:8000).
 */
window.FrioApi = (() => {
    const host = window.location.hostname || 'localhost';
    const BASE_URL = window.FRIO_API_BASE || `http://${host}:8000`;

    async function request(path, options = {}) {
        const response = await fetch(`${BASE_URL}${path}`, {
            credentials: 'include',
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
            const detail = Array.isArray(data.detail)
                ? data.detail.map((e) => e.msg).join(', ')
                : data.detail;
            const error = new Error(detail || `HTTP ${response.status}`);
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
        logout: () => request('/auth/logout', { method: 'POST' }),
        products: () => request('/api/products'),
        getProduct: (id) => request(`/api/products/${encodeURIComponent(id)}`),
        createProduct: (product) =>
            request('/api/products', {
                method: 'POST',
                body: JSON.stringify(product),
            }),
        updateProduct: (id, product) =>
            request(`/api/products/${encodeURIComponent(id)}`, {
                method: 'PUT',
                body: JSON.stringify(product),
            }),
        deleteProduct: (id) =>
            request(`/api/products/${encodeURIComponent(id)}`, {
                method: 'DELETE',
            }),
        orders: () => request('/api/orders'),
        createOrder: (items) =>
            request('/api/orders', {
                method: 'POST',
                body: JSON.stringify({ items }),
            }),
        payOrder: (orderId) =>
            request(`/api/payments/${encodeURIComponent(orderId)}`, { method: 'POST' }),
        graphql: (query, variables = {}) =>
            request('/graphql', {
                method: 'POST',
                body: JSON.stringify({ query, variables }),
            }),
    };
})();