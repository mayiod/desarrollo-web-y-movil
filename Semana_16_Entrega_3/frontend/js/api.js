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
        async graphql(query, variables = {}) {
            const response = await fetch(`${BASE_URL}/graphql`, {
                method: 'POST',
                credentials: 'include',
                headers: {
                    'Content-Type': 'application/json',
                    'Accept': 'application/json',
                },
                body: JSON.stringify({ query, variables }),
            });

            const payload = await response.json().catch(() => ({}));
            if (!response.ok) {
                throw new Error(payload.detail || `Error HTTP ${response.status} en GraphQL`);
            }
            if (Array.isArray(payload.errors) && payload.errors.length > 0) {
                const err = new Error(payload.errors[0].message || 'Error en consulta GraphQL');
                err.graphqlErrors = payload.errors;
                throw err;
            }
            return payload.data;
        },
        payOrder: (orderId) =>
            request(`/api/payments/${encodeURIComponent(orderId)}`, { method: 'POST' }),
        graphql: (query, variables = {}) =>
            request('/graphql', {
                method: 'POST',
                body: JSON.stringify({ query, variables }),
            }),
    };
})();