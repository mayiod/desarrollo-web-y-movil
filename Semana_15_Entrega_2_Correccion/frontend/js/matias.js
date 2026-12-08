/**
 * Funcionalidad de Matías (no toca stock, administración ni datos de usuario):
 *  - Pestaña "Ver producto" (detalle de un producto del catálogo).
 *  - Pestaña "Pasarela de pago" (pedido + pago contra el API Gateway).
 *  - Botón de cerrar sesión.
 *  - Botón para ver/mostrar la contraseña.
 *
 * Todas las llamadas van al API Gateway (:8000) mediante window.FrioApi.
 */
(function () {
    'use strict';

    const CART_KEY = 'frio_cart';
    let currentUser = null;

    const catalogById = new Map();
    const catalogByName = new Map();

    const byId = (id) => document.getElementById(id);
    const inPagesDir = () => document.body.dataset.pageRoot === 'pages';
    const rootPath = (path) => (inPagesDir() ? `../${path}` : path);
    const pagePath = (name) => (inPagesDir() ? name : `pages/${name}`);
    const money = (value) => `$${Number(value || 0).toLocaleString('es-CL')} CLP`;

    function readCart() {
        try {
            const data = JSON.parse(localStorage.getItem(CART_KEY) || '[]');
            return Array.isArray(data) ? data : [];
        } catch (_) {
            return [];
        }
    }

    function writeCart(items) {
        try {
            localStorage.setItem(CART_KEY, JSON.stringify(items));
        } catch (_) { /* almacenamiento no disponible */ }
    }

    async function loadCatalog() {
        if (!window.FrioApi || !currentUser) return;
        try {
            const data = await window.FrioApi.products();
            catalogById.clear();
            catalogByName.clear();
            (data.products || []).forEach((producto) => {
                catalogById.set(String(producto.id), producto);
                catalogByName.set(producto.name, producto);
            });
        } catch (_) {
            // Sin sesión no hay catálogo; se reintenta al iniciar sesión.
        }
    }

    // Expuesto para que main.js sepa el id del producto al agregarlo al carrito.
    window.FrioCatalog = {
        idFor(name) {
            const producto = catalogByName.get(name);
            return producto ? producto.id : null;
        },
        product(id) {
            return catalogById.get(String(id)) || null;
        },
        reload: loadCatalog,
    };

    function applySession(user) {
        currentUser = user || null;
        const loginBtn = byId('login-btn');
        const logoutBtn = byId('logout-btn');
        const sessionLabel = byId('session-label');
        if (loginBtn) loginBtn.style.display = currentUser ? 'none' : '';
        if (logoutBtn) logoutBtn.style.display = currentUser ? 'inline-flex' : 'none';
        if (sessionLabel) sessionLabel.textContent = currentUser ? `Hola, ${currentUser.username}` : '';
        document.dispatchEvent(new CustomEvent('frio:session', { detail: currentUser }));
    }

    window.FrioSession = {
        get user() { return currentUser; },
        setUser(user) {
            applySession(user);
            if (user) loadCatalog();
        },
    };

    function openModal(id) {
        const modal = byId(id);
        if (!modal) return;
        modal.style.display = 'flex';
        setTimeout(() => modal.classList.add('show'), 10);
    }

    function closeModal(id) {
        const modal = byId(id);
        if (!modal) return;
        modal.classList.remove('show');
        setTimeout(() => modal.style.display = 'none', 300);
    }

    function alerta(tipo, mensaje) {
        return `<div class="alert alert-${tipo}" role="alert">${mensaje}</div>`;
    }

    document.addEventListener('DOMContentLoaded', async () => {
        // 0) Los iconos accionables también responden a teclado.
        ['search-btn', 'login-btn', 'cart-btn'].forEach((id) => {
            const control = byId(id);
            if (!control) return;
            control.addEventListener('keydown', (e) => {
                if (e.key === 'Enter' || e.key === ' ') {
                    e.preventDefault();
                    control.click();
                }
            });
        });

        // 1) Botón para ver la contraseña (en todos los formularios de login).
        document.querySelectorAll('[data-password-toggle]').forEach((boton) => {
            boton.addEventListener('click', () => {
                const input = byId(boton.dataset.passwordToggle);
                if (!input) return;
                const eraVisible = input.type === 'text';
                input.type = eraVisible ? 'password' : 'text';
                boton.textContent = eraVisible ? 'Ver' : 'Ocultar';
                boton.setAttribute('aria-label', eraVisible ? 'Mostrar contraseña' : 'Ocultar contraseña');
                boton.setAttribute('aria-pressed', String(!eraVisible));
            });
        });

        // 2) Botón de cerrar sesión.
        const logoutBtn = byId('logout-btn');
        if (logoutBtn) {
            logoutBtn.addEventListener('click', async () => {
                logoutBtn.disabled = true;
                try {
                    await window.FrioApi.logout();
                } catch (_) {
                    // Igualmente se limpia la sesión en el navegador.
                }
                applySession(null);
                catalogById.clear();
                catalogByName.clear();
                logoutBtn.disabled = false;
                if (document.body.dataset.requiresSession === 'true') {
                    window.location.href = rootPath('index.html');
                }
            });
        }

        // 3) En index.html main.js ya gestiona modales y login; en el resto lo hace este módulo.
        const paginaPrincipal = Boolean(byId('api-status'));
        if (!paginaPrincipal) {
            configurarModales();
            configurarLogin();
            renderizarCarritoModal();
        }

        // 4) Sesión inicial (una sola llamada a /auth/me por carga de página).
        try {
            currentUser = await window.FrioApi.me();
        } catch (_) {
            currentUser = null;
        }
        if (!currentUser && document.body.dataset.requiresSession === 'true') {
            window.location.href = rootPath('index.html');
            return;
        }
        applySession(currentUser);
        if (currentUser) await loadCatalog();

        // 5) Enlaces "Ver producto" dentro de las tarjetas del catálogo.
        configurarEnlacesProducto();

        // 6) Botón "Proceder al pago" del carrito -> pestaña de pasarela.
        const checkoutBtn = byId('checkout-btn');
        if (checkoutBtn) {
            checkoutBtn.addEventListener('click', () => {
                if (!readCart().length) {
                    window.location.href = `${rootPath('index.html')}#sabores`;
                    return;
                }
                window.location.href = pagePath('pago.html');
            });
        }

        // 7) Páginas nuevas.
        if (document.body.dataset.page === 'product') renderizarProducto();
        if (document.body.dataset.page === 'payment') renderizarPago();
    });

    function configurarModales() {
        const loginBtn = byId('login-btn');
        const cartBtn = byId('cart-btn');
        const closeLogin = byId('closeLogin');
        const closeCart = byId('closeCart');
        if (loginBtn) loginBtn.addEventListener('click', () => openModal('loginModal'));
        if (cartBtn) cartBtn.addEventListener('click', () => openModal('cartModal'));
        if (closeLogin) closeLogin.addEventListener('click', () => closeModal('loginModal'));
        if (closeCart) closeCart.addEventListener('click', () => closeModal('cartModal'));
        window.addEventListener('click', (event) => {
            if (event.target === byId('loginModal')) closeModal('loginModal');
            if (event.target === byId('cartModal')) closeModal('cartModal');
        });
    }

    function configurarLogin() {
        const form = byId('loginForm');
        if (!form) return;
        form.addEventListener('submit', async (event) => {
            event.preventDefault();
            const status = byId('login-status');
            const usuarioInput = byId('username') || byId('email');
            const username = (usuarioInput ? usuarioInput.value : '').trim();
            const password = byId('password') ? byId('password').value : '';
            if (status) status.textContent = 'Autenticando contra el API Gateway...';
            try {
                await window.FrioApi.login(username, password);
                const user = await window.FrioApi.me();
                applySession(user);
                await loadCatalog();
                if (status) status.innerHTML = '<span class="text-success">Sesión iniciada: cookie HttpOnly recibida del Gateway.</span>';
                closeModal('loginModal');
                if (document.body.dataset.page === 'payment') renderizarPago();
                if (document.body.dataset.page === 'product') renderizarProducto();
            } catch (error) {
                if (status) status.innerHTML = `<span class="text-danger">${error.message}</span>`;
            }
        });
    }

    function renderizarCarritoModal() {
        const contenedor = document.querySelector('.cart-items-container');
        const totalElemento = document.querySelector('.cart-total span');
        if (!contenedor || !totalElemento) return;
        const carrito = readCart();
        if (!carrito.length) {
            contenedor.innerHTML = '<p class="empty-cart-msg">Tu carrito está vacío.</p>';
            totalElemento.textContent = money(0);
            return;
        }
        let total = 0;
        contenedor.innerHTML = carrito.map((item, indice) => {
            total += item.price * item.quantity;
            return `
                <div class="d-flex justify-content-between align-items-center border-bottom pb-2 mb-2">
                    <div>
                        <div class="fw-bold">${item.name}</div>
                        <small class="text-muted">${money(item.price)} x ${item.quantity}</small>
                    </div>
                    <button type="button" class="btn btn-link text-danger p-0 fs-4" data-remove-item="${indice}"
                        aria-label="Eliminar">&times;</button>
                </div>`;
        }).join('');
        totalElemento.textContent = money(total);
        contenedor.querySelectorAll('[data-remove-item]').forEach((boton) => {
            boton.addEventListener('click', () => {
                const actualizado = readCart();
                actualizado.splice(Number(boton.dataset.removeItem), 1);
                writeCart(actualizado);
                renderizarCarritoModal();
            });
        });
    }

    function configurarEnlacesProducto() {
        document.querySelectorAll('.product-card').forEach((card) => {
            if (!card.querySelector('.product-info') || card.querySelector('.btn-detail')) return;
            const enlace = document.createElement('button');
            enlace.type = 'button';
            enlace.className = 'btn-detail';
            enlace.textContent = 'Ver producto';
            enlace.addEventListener('click', () => {
                const nombre = card.querySelector('.product-name');
                const producto = catalogByName.get(nombre ? nombre.textContent.trim() : '');
                if (!currentUser || !producto) {
                    if (byId('loginModal')) {
                        openModal('loginModal');
                        const status = byId('login-status');
                        if (status) status.textContent = 'Inicia sesión para ver el detalle del producto.';
                    } else {
                        window.location.href = `${pagePath('producto.html')}?id=1`;
                    }
                    return;
                }
                window.location.href = `${pagePath('producto.html')}?id=${encodeURIComponent(producto.id)}`;
            });
            card.querySelector('.product-info').appendChild(enlace);
        });
    }

    async function renderizarProducto() {
        const contenedor = byId('producto-detalle');
        if (!contenedor) return;
        if (!currentUser) {
            contenedor.innerHTML = alerta('warning',
                `Inicia sesión para ver el producto. <a href="${rootPath('index.html')}" class="alert-link">Ir al inicio</a>`);
            return;
        }
        const id = new URLSearchParams(window.location.search).get('id') || '1';
        try {
            const producto = await window.FrioApi.getProduct(id);
            catalogById.set(String(producto.id), producto);
            catalogByName.set(producto.name, producto);
            contenedor.innerHTML = `
                <div class="row g-4 align-items-center">
                    <div class="col-md-5 text-center">
                        <img src="${rootPath(producto.image)}" alt="${producto.alt || producto.name}"
                             class="img-fluid rounded shadow-sm producto-imagen">
                    </div>
                    <div class="col-md-7">
                        <div class="d-flex gap-2 mb-3">
                            <span class="badge bg-success">${producto.category === 'helado' ? 'Helado' : 'Paleta'}</span>
                            ${producto.tag ? `<span class="badge bg-warning text-dark">${producto.tag}</span>` : ''}
                        </div>
                        <h1>${producto.name}</h1>
                        <div class="product-price mb-3">${money(producto.price)}</div>
                        <p class="text-muted">
                            Elaborado artesanalmente con fruta de temporada, sin colorantes ni saborizantes artificiales.
                            Despachamos frío, a domicilio.
                        </p>
                        <div class="d-flex flex-wrap gap-2">
                            <button type="button" id="detail-add-cart" class="btn btn-solid">Agregar al carrito</button>
                            <a href="${rootPath('index.html')}#sabores" class="btn btn-outline-secondary">Volver al catálogo</a>
                        </div>
                        <p id="detail-cart-msg" class="small text-success mt-3 mb-0" role="status"></p>
                    </div>
                </div>`;
            byId('detail-add-cart').addEventListener('click', () => {
                const carrito = readCart();
                const existente = carrito.find((item) => item.id === producto.id);
                if (existente) {
                    existente.quantity++;
                } else {
                    carrito.push({ id: producto.id, name: producto.name, price: producto.price, quantity: 1 });
                }
                writeCart(carrito);
                renderizarCarritoModal();
                byId('detail-cart-msg').textContent = '✓ Agregado al carrito';
            });
        } catch (error) {
            contenedor.innerHTML = alerta('danger', `No se pudo cargar el producto: ${error.message}`);
        }
    }

    async function renderizarPago() {
        const contenedor = byId('pago-contenido');
        if (!contenedor) return;
        if (!currentUser) {
            contenedor.innerHTML = alerta('warning',
                `Inicia sesión para usar la pasarela de pago. <a href="${rootPath('index.html')}" class="alert-link">Ir al inicio</a>`);
            return;
        }

        let carrito = readCart();
        if (!carrito.length) {
            contenedor.innerHTML = alerta('info',
                `Tu carrito está vacío. <a href="${rootPath('index.html')}#sabores" class="alert-link">Ver los sabores</a>`);
            return;
        }

        await loadCatalog();
        // Si el carrito viene de una sesión anterior, se recupera el id por nombre.
        carrito = carrito.map((item) => ({
            ...item,
            id: item.id || (catalogByName.has(item.name) ? catalogByName.get(item.name).id : null),
        }));
        if (carrito.some((item) => !item.id)) {
            contenedor.innerHTML = alerta('danger',
                `Hay productos sin identificador en el carrito. <a href="${rootPath('index.html')}#sabores" class="alert-link">Volver al catálogo</a>`);
            return;
        }
        writeCart(carrito);

        const total = carrito.reduce((suma, item) => suma + item.price * item.quantity, 0);
        const filas = carrito.map((item) => `
            <li class="d-flex justify-content-between border-bottom py-2">
                <span>${item.name} <small class="text-muted">x ${item.quantity}</small></span>
                <strong>${money(item.price * item.quantity)}</strong>
            </li>`).join('');

        contenedor.innerHTML = `
            <div class="row g-4">
                <div class="col-lg-6">
                    <div class="card border-0 shadow-sm h-100">
                        <div class="card-body p-4">
                            <h2 class="h4 mb-3">Resumen del pedido</h2>
                            <ul class="list-unstyled mb-3">${filas}</ul>
                            <div class="d-flex justify-content-between fs-5 fw-bold">
                                <span>Total</span><span>${money(total)}</span>
                            </div>
                            <p class="small text-muted mt-3 mb-0">
                                El total se confirma en el servidor con los precios de la base de datos.
                            </p>
                        </div>
                    </div>
                </div>
                <div class="col-lg-6">
                    <div class="card border-0 shadow-sm h-100">
                        <div class="card-body p-4">
                            <h2 class="h4 mb-3">Datos de pago</h2>
                            <div class="alert alert-secondary small" role="note">
                                Pasarela de demostración: los datos de la tarjeta <strong>no se envían</strong> al servidor.
                            </div>
                            <form id="pay-form" novalidate>
                                <div class="mb-3">
                                    <label for="pay-name" class="form-label">Nombre en la tarjeta</label>
                                    <input type="text" id="pay-name" class="form-control" placeholder="Ana Pérez" required>
                                </div>
                                <div class="mb-3">
                                    <label for="pay-card" class="form-label">Número de tarjeta</label>
                                    <input type="text" id="pay-card" class="form-control" inputmode="numeric"
                                           placeholder="4242 4242 4242 4242" maxlength="19" required>
                                </div>
                                <div class="row g-3 mb-3">
                                    <div class="col-6">
                                        <label for="pay-expiry" class="form-label">Vencimiento</label>
                                        <input type="text" id="pay-expiry" class="form-control" placeholder="MM/AA"
                                               maxlength="5" required>
                                    </div>
                                    <div class="col-6">
                                        <label for="pay-cvv" class="form-label">CVV</label>
                                        <input type="password" id="pay-cvv" class="form-control" placeholder="123"
                                               inputmode="numeric" maxlength="4" required>
                                    </div>
                                </div>
                                <button type="submit" class="btn btn-solid w-100">Pagar ahora</button>
                                <p id="pay-status" class="small mt-3 mb-0" role="status"></p>
                            </form>
                        </div>
                    </div>
                </div>
            </div>`;

        byId('pay-form').addEventListener('submit', async (event) => {
            event.preventDefault();
            const status = byId('pay-status');
            const boton = event.target.querySelector('button[type="submit"]');
            const numero = byId('pay-card').value.replace(/\s/g, '');
            const vencimiento = byId('pay-expiry').value.trim();
            const cvv = byId('pay-cvv').value.trim();

            if (!byId('pay-name').value.trim()) return mostrarErrorPago('Ingresa el nombre en la tarjeta.');
            if (!/^\d{16}$/.test(numero)) return mostrarErrorPago('El número de tarjeta debe tener 16 dígitos.');
            if (!/^\d{2}\/\d{2}$/.test(vencimiento)) return mostrarErrorPago('El vencimiento debe tener formato MM/AA.');
            if (!/^\d{3,4}$/.test(cvv)) return mostrarErrorPago('El CVV debe tener 3 o 4 dígitos.');

            boton.disabled = true;
            boton.textContent = 'Procesando...';
            status.textContent = '';
            try {
                // 1) Crear el pedido (precio calculado en el backend) y 2) pagarlo.
                const pedido = await window.FrioApi.createOrder(
                    carrito.map((item) => ({ product_id: item.id, quantity: item.quantity })));
                const resultado = await window.FrioApi.payOrder(pedido.id);
                writeCart([]);
                contenedor.innerHTML = `
                    ${alerta('success', `<strong>¡Pago aprobado!</strong> Pedido #${resultado.pedido_id} — ${money(resultado.monto)} — pago: ${resultado.estado}${resultado.confirmado ? ' y pedido confirmado' : ''}.`)}
                    <div class="d-flex flex-wrap gap-2">
                        <a class="btn btn-solid" href="${pagePath('producto.html')}?id=${carrito[0].id}">Ver producto</a>
                        <a class="btn btn-outline-secondary" href="${rootPath('index.html')}">Volver al inicio</a>
                    </div>`;
            } catch (error) {
                boton.disabled = false;
                boton.textContent = 'Pagar ahora';
                mostrarErrorPago(error.message);
            }
        });

        function mostrarErrorPago(mensaje) {
            const status = byId('pay-status');
            if (status) status.innerHTML = `<span class="text-danger">${mensaje}</span>`;
        }
    }
})();
