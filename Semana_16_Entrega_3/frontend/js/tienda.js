/**
 * Módulo de Stock Real, Administración de Productos e Información de Usuario.
 * Se acopla con FrioApi y con los eventos de sesión de matias.js sin modificarlo.
 */
window.FrioTienda = (() => {
    'use strict';

    const byId = (id) => document.getElementById(id);
    const inPagesDir = () => document.body.dataset.pageRoot === 'pages';
    const rootPath = (path) => (inPagesDir() ? `../${path}` : path);
    const pagePath = (name) => (inPagesDir() ? name : `pages/${name}`);
    const money = (value) => `$${Number(value || 0).toLocaleString('es-CL')} CLP`;

    let productosCache = [];

    function escapeHtml(texto) {
        const div = document.createElement('div');
        div.textContent = texto ?? '';
        return div.innerHTML;
    }

    function normalizarImagen(ruta) {
        if (!ruta) return rootPath('assets/img/logo.png');
        const limpia = ruta.replace(/^\.\//, '');
        return rootPath(limpia);
    }

    function actualizarNavbarPorRol(user) {
        const navUsuario = byId('nav-usuario');
        const navAdmin = byId('nav-admin');
        const sessionLabel = byId('session-label');

        const esAdmin = Boolean(user && Array.isArray(user.roles) && user.roles.includes('admin'));

        if (navUsuario) navUsuario.style.display = user ? '' : 'none';
        if (navAdmin) navAdmin.style.display = esAdmin ? '' : 'none';

        if (sessionLabel && user) {
            sessionLabel.innerHTML = `<a href="${pagePath('usuario.html')}" class="text-decoration-none text-muted fw-semibold">Hola, ${escapeHtml(user.username)}</a>`;
        }
    }

    function badgeStockHtml(stockKg) {
        const stock = Number(stockKg ?? 0);
        if (stock <= 0) {
            return '<span class="badge bg-danger mb-2">Sin stock (0 kg)</span>';
        }
        if (stock <= 5) {
            return `<span class="badge bg-warning text-dark mb-2">¡Últimos ${stock} kg!</span>`;
        }
        return `<span class="badge bg-success mb-2">Stock disponible: ${stock} kg</span>`;
    }

    function crearTarjetaProducto(producto, esExtra) {
        const stock = Number(producto.stock_kg ?? 0);
        const sinStock = stock <= 0;
        const claseExtra = esExtra
            ? (producto.category === 'helado' ? ' extra-helados' : ' extra-paletas')
            : '';

        const card = document.createElement('div');
        card.className = `product-card${claseExtra}`;
        card.dataset.productId = producto.id;
        card.dataset.stockKg = stock;
        if (esExtra) card.style.display = 'none';

        card.innerHTML = `
            <div class="product-image">
                ${producto.tag ? `<span class="tag">${escapeHtml(producto.tag)}</span>` : ''}
                <img src="${normalizarImagen(producto.image)}" alt="${escapeHtml(producto.alt || producto.name)}">
            </div>
            <div class="product-info">
                <h4 class="product-name">${escapeHtml(producto.name)}</h4>
                <div>${badgeStockHtml(stock)}</div>
                <div class="product-price">${money(producto.price)}</div>
                <button type="button" class="btn-cart add-to-cart" ${sinStock ? 'disabled style="opacity:0.55;cursor:not-allowed;"' : ''}>
                    ${sinStock ? 'Agotado' : 'Agregar al carrito'}
                </button>
                <a href="${pagePath('producto.html')}?id=${encodeURIComponent(producto.id)}" class="btn-detail text-center text-decoration-none">
                    Ver producto
                </a>
            </div>
        `;
        return card;
    }

    function renderCatalogoReal(productos) {
        productosCache = Array.isArray(productos) ? productos : [];

        const heladosGrid = byId('helados-grid');
        const paletasGrid = byId('paletas-grid');
        if (!heladosGrid || !paletasGrid) return;

        const helados = productosCache.filter((p) => p.category === 'helado');
        const paletas = productosCache.filter((p) => p.category === 'paleta');

        heladosGrid.innerHTML = '';
        helados.forEach((prod, idx) => {
            const esExtra = prod.visible_inicial === false || idx >= 3;
            heladosGrid.appendChild(crearTarjetaProducto(prod, esExtra));
        });

        paletasGrid.innerHTML = '';
        paletas.forEach((prod, idx) => {
            const esExtra = prod.visible_inicial === false || idx >= 3;
            paletasGrid.appendChild(crearTarjetaProducto(prod, esExtra));
        });

        const btnMoreHelados = byId('load-more-helados');
        if (btnMoreHelados) {
            const hayExtraHelados = heladosGrid.querySelectorAll('.extra-helados').length > 0;
            btnMoreHelados.style.display = hayExtraHelados ? 'inline-block' : 'none';
        }

        const btnMorePaletas = byId('load-more-paletas');
        if (btnMorePaletas) {
            const hayExtraPaletas = paletasGrid.querySelectorAll('.extra-paletas').length > 0;
            btnMorePaletas.style.display = hayExtraPaletas ? 'inline-block' : 'none';
        }

        if (window.FrioCatalog && typeof window.FrioCatalog.reload === 'function') {
            window.FrioCatalog.reload();
        }
    }

    function stockDisponiblePorNombre(nombre) {
        const encontrado = productosCache.find((p) => p.name === nombre);
        return encontrado ? Number(encontrado.stock_kg ?? 0) : Infinity;
    }

    // --- Vista: Detalle de Producto (inyecta el stock real en producto.html) ---
    async function mostrarStockEnDetalleProducto() {
        if (document.body.dataset.page !== 'product') return;
        const id = new URLSearchParams(window.location.search).get('id') || '1';
        try {
            const producto = await window.FrioApi.getProduct(id);
            const esperarRender = setInterval(() => {
                const precioEl = document.querySelector('#producto-detalle .product-price');
                const btnAdd = byId('detail-add-cart');
                if (!precioEl) return;
                clearInterval(esperarRender);

                if (!byId('detail-stock-badge')) {
                    const contenedorBadge = document.createElement('div');
                    contenedorBadge.id = 'detail-stock-badge';
                    contenedorBadge.className = 'mb-3';
                    contenedorBadge.innerHTML = badgeStockHtml(producto.stock_kg);
                    precioEl.insertAdjacentElement('afterend', contenedorBadge);
                }
                if (btnAdd && Number(producto.stock_kg) <= 0) {
                    btnAdd.disabled = true;
                    btnAdd.textContent = 'Sin stock disponible';
                }
            }, 80);
            setTimeout(() => clearInterval(esperarRender), 3000);
        } catch (_) { /* manejado por matias.js */ }
    }

    // --- Vista: Pestaña de Administrador (pages/admin.html) ---
    async function inicializarAdmin() {
        const contenedor = byId('admin-contenido');
        if (!contenedor) return;

        let user = window.FrioSession ? window.FrioSession.user : null;
        if (!user) {
            try { user = await window.FrioApi.me(); } catch (_) { user = null; }
        }

        if (!user || !Array.isArray(user.roles) || !user.roles.includes('admin')) {
            contenedor.innerHTML = `
                <div class="alert alert-danger" role="alert">
                    <strong>Acceso denegado (403):</strong> Esta pestaña es exclusiva para usuarios con rol <code>admin</code>.
                    <a href="${rootPath('index.html')}" class="alert-link">Volver al inicio</a>
                </div>`;
            return;
        }

        const form = byId('admin-product-form');
        const statusEl = byId('admin-form-status');
        const tablaBody = byId('admin-products-tbody');

        async function cargarTablaInventario() {
            if (!tablaBody) return;
            tablaBody.innerHTML = '<tr><td colspan="6" class="text-muted">Cargando inventario desde SQLite...</td></tr>';
            try {
                const data = await window.FrioApi.products();
                const lista = data.products || [];
                if (!lista.length) {
                    tablaBody.innerHTML = '<tr><td colspan="6" class="text-muted">No hay productos registrados.</td></tr>';
                    return;
                }
                tablaBody.innerHTML = lista.map((p) => `
                    <tr>
                        <td>#${p.id}</td>
                        <td>
                            <div class="d-flex align-items-center gap-2">
                                <img src="${normalizarImagen(p.image)}" alt="${escapeHtml(p.name)}" width="40" height="40" class="rounded object-fit-cover">
                                <div>
                                    <div class="fw-semibold">${escapeHtml(p.name)}</div>
                                    ${p.tag ? `<span class="badge bg-warning text-dark">${escapeHtml(p.tag)}</span>` : ''}
                                </div>
                            </div>
                        </td>
                        <td class="text-capitalize">${escapeHtml(p.category)}</td>
                        <td>${money(p.price)}</td>
                        <td>
                            <div class="input-group input-group-sm" style="max-width: 145px;">
                                <input type="number" step="0.5" min="0" class="form-control" id="stock-input-${p.id}" value="${p.stock_kg}">
                                <span class="input-group-text">kg</span>
                            </div>
                        </td>
                        <td class="text-end">
                            <button type="button" class="btn btn-sm btn-outline-success me-1" data-save-stock="${p.id}">Guardar stock</button>
                            <button type="button" class="btn btn-sm btn-outline-danger" data-delete-prod="${p.id}">Eliminar</button>
                        </td>
                    </tr>
                `).join('');

                tablaBody.querySelectorAll('[data-save-stock]').forEach((btn) => {
                    btn.addEventListener('click', async () => {
                        const id = Number(btn.dataset.saveStock);
                        const prod = lista.find((item) => item.id === id);
                        const nuevoStock = parseFloat(byId(`stock-input-${id}`).value);
                        if (!prod || Number.isNaN(nuevoStock) || nuevoStock < 0) return;

                        btn.disabled = true;
                        try {
                            await window.FrioApi.updateProduct(id, {
                                name: prod.name,
                                category: prod.category,
                                price: prod.price,
                                tag: prod.tag || '',
                                stock_kg: nuevoStock,
                                image: prod.image || '',
                                alt: prod.alt || prod.name,
                                visible_inicial: Boolean(prod.visible_inicial),
                            });
                            statusEl.innerHTML = `<span class="text-success">✓ Stock de "${escapeHtml(prod.name)}" actualizado a ${nuevoStock} kg.</span>`;
                            await cargarTablaInventario();
                        } catch (err) {
                            statusEl.innerHTML = `<span class="text-danger">Error al actualizar: ${escapeHtml(err.message)}</span>`;
                            btn.disabled = false;
                        }
                    });
                });

                tablaBody.querySelectorAll('[data-delete-prod]').forEach((btn) => {
                    btn.addEventListener('click', async () => {
                        const id = Number(btn.dataset.deleteProd);
                        if (!confirm(`¿Eliminar el producto #${id} del inventario?`)) return;
                        btn.disabled = true;
                        try {
                            await window.FrioApi.deleteProduct(id);
                            statusEl.innerHTML = `<span class="text-success">✓ Producto #${id} eliminado.</span>`;
                            await cargarTablaInventario();
                        } catch (err) {
                            statusEl.innerHTML = `<span class="text-danger">Error al eliminar: ${escapeHtml(err.message)}</span>`;
                            btn.disabled = false;
                        }
                    });
                });
            } catch (error) {
                tablaBody.innerHTML = `<tr><td colspan="6" class="text-danger">Error: ${escapeHtml(error.message)}</td></tr>`;
            }
        }

        if (form) {
            form.addEventListener('submit', async (e) => {
                e.preventDefault();
                const submitBtn = form.querySelector('button[type="submit"]');
                const nombre = byId('prod-name').value.trim();
                const categoria = byId('prod-category').value;
                const precio = parseInt(byId('prod-price').value, 10);
                const stockKg = parseFloat(byId('prod-stock').value);
                const tag = byId('prod-tag').value.trim();
                const imagenSelect = byId('prod-image').value;
                const imagenCustom = byId('prod-image-custom').value.trim();
                const visibleInicial = byId('prod-visible').checked;

                const payload = {
                    name: nombre,
                    category: categoria,
                    price: precio,
                    tag,
                    stock_kg: stockKg,
                    image: imagenCustom || imagenSelect,
                    alt: nombre,
                    visible_inicial: visibleInicial,
                };

                submitBtn.disabled = true;
                statusEl.textContent = 'Guardando producto en Inventory Service vía API Gateway...';
                try {
                    const creado = await window.FrioApi.createProduct(payload);
                    statusEl.innerHTML = `<span class="text-success">✓ Producto <strong>${escapeHtml(creado.name)}</strong> creado (ID #${creado.id}, stock ${creado.stock_kg} kg).</span>`;
                    form.reset();
                    byId('prod-visible').checked = true;
                    await cargarTablaInventario();
                } catch (error) {
                    statusEl.innerHTML = `<span class="text-danger">No se pudo crear el producto: ${escapeHtml(error.message)}</span>`;
                } finally {
                    submitBtn.disabled = false;
                }
            });
        }

        await cargarTablaInventario();
    }

    // --- Vista: Pestaña de Información del Usuario (pages/usuario.html) ---
    async function inicializarPerfilUsuario() {
        const contenedor = byId('usuario-contenido');
        if (!contenedor) return;

        try {
            const usuario = await window.FrioApi.me();
            actualizarNavbarPorRol(usuario);

            const esAdmin = Array.isArray(usuario.roles) && usuario.roles.includes('admin');
            const badgesRoles = (usuario.roles || [])
                .map((rol) =>
                    rol === 'admin'
                        ? '<span class="badge bg-warning text-dark text-uppercase">Administrador</span>'
                        : `<span class="badge bg-success text-uppercase">${escapeHtml(rol)}</span>`
                )
                .join(' ');

            let carrito = [];
            try {
                carrito = JSON.parse(localStorage.getItem('frio_cart') || '[]');
            } catch (_) { carrito = []; }

            contenedor.innerHTML = `
                <div class="row g-4">
                    <div class="col-lg-6">
                        <div class="card border-0 shadow-sm h-100">
                            <div class="card-body p-4">
                                <div class="d-flex align-items-center gap-3 mb-4">
                                    <img src="${rootPath('assets/img/usuario.png')}" alt="Avatar usuario" width="56" height="56" class="rounded-circle bg-light p-2 border">
                                    <div>
                                        <h2 class="h4 mb-1">${escapeHtml(usuario.username)}</h2>
                                        <div>${badgesRoles}</div>
                                    </div>
                                </div>

                                <ul class="list-group list-group-flush mb-4">
                                    <li class="list-group-item d-flex justify-content-between px-0">
                                        <span class="text-muted">ID de Usuario</span>
                                        <strong><code>${escapeHtml(String(usuario.user_id))}</code></strong>
                                    </li>
                                    <li class="list-group-item d-flex justify-content-between px-0">
                                        <span class="text-muted">Nombre de Usuario</span>
                                        <strong>${escapeHtml(usuario.username)}</strong>
                                    </li>
                                    <li class="list-group-item d-flex justify-content-between px-0">
                                        <span class="text-muted">Estado de Sesión</span>
                                        <span class="badge bg-success">${usuario.active ? 'Activa (Cookie HttpOnly)' : 'Inactiva'}</span>
                                    </li>
                                    <li class="list-group-item d-flex justify-content-between px-0">
                                        <span class="text-muted">Permisos</span>
                                        <span>${esAdmin ? 'Catálogo, Compras y Gestión de Inventario' : 'Catálogo y Compras'}</span>
                                    </li>
                                </ul>

                                <div class="d-flex flex-wrap gap-2">
                                    ${esAdmin ? `<a href="${pagePath('admin.html')}" class="btn btn-solid">Ir al Panel Admin</a>` : ''}
                                    <a href="${rootPath('index.html')}#sabores" class="btn btn-outline-secondary">Explorar Catálogo</a>
                                </div>
                            </div>
                        </div>
                    </div>

                    <div class="col-lg-6">
                        <div class="card border-0 shadow-sm h-100">
                            <div class="card-body p-4">
                                <h2 class="h4 mb-3">Actividad y Pedidos</h2>
                                <div id="usuario-pedidos-lista">
                                    <p class="text-muted small">Consultando historial en el servidor...</p>
                                </div>
                                <hr>
                                <h3 class="h6 text-uppercase text-muted mb-2">Carrito activo en este navegador</h3>
                                ${carrito.length
                                    ? `<p class="mb-2">Tienes <strong>${carrito.reduce((acc, i) => acc + i.quantity, 0)}</strong> producto(s) listos para pagar.</p>
                                       <a href="${pagePath('pago.html')}" class="btn btn-sm btn-solid">Ir a Pasarela de Pago</a>`
                                    : '<p class="text-muted small mb-0">No tienes productos pendientes en el carrito.</p>'
                                }
                            </div>
                        </div>
                    </div>
                </div>
            `;

            const pedidosDiv = byId('usuario-pedidos-lista');
            try {
                const dataPedidos = await window.FrioApi.orders();
                const lista = Array.isArray(dataPedidos) ? dataPedidos : (dataPedidos.orders || []);
                if (!lista.length) {
                    pedidosDiv.innerHTML = '<p class="text-muted small mb-0">Aún no registras pedidos confirmados.</p>';
                } else {
                    pedidosDiv.innerHTML = `
                        <ul class="list-group list-group-flush">
                            ${lista.map((o) => `
                                <li class="list-group-item d-flex justify-content-between align-items-center px-0">
                                    <span>Pedido <strong>#${o.id}</strong> — <span class="badge bg-secondary">${escapeHtml(o.status || o.estado || 'creado')}</span></span>
                                    <strong>${money(o.total || o.monto || 0)}</strong>
                                </li>
                            `).join('')}
                        </ul>`;
                }
            } catch (_) {
                pedidosDiv.innerHTML = `
                    <div class="alert alert-light border small mb-0">
                        Sesión verificada contra <code>Clients Service</code> vía <code>API Gateway</code>.
                        Para realizar una compra y descontar stock real, agrega sabores desde el catálogo y finaliza en la pasarela.
                    </div>`;
            }
        } catch (error) {
            contenedor.innerHTML = `
                <div class="alert alert-warning">
                    Debes iniciar sesión para ver tu perfil. <a href="${rootPath('index.html')}" class="alert-link">Ir al inicio</a>
                </div>`;
        }
    }

    document.addEventListener('frio:session', (event) => {
        actualizarNavbarPorRol(event.detail);
    });

    document.addEventListener('DOMContentLoaded', () => {
        if (window.FrioSession && window.FrioSession.user) {
            actualizarNavbarPorRol(window.FrioSession.user);
        }
        mostrarStockEnDetalleProducto();
        if (document.body.dataset.page === 'admin') inicializarAdmin();
        if (document.body.dataset.page === 'profile') inicializarPerfilUsuario();
    });

    return {
        renderCatalogoReal,
        stockDisponiblePorNombre,
        actualizarNavbarPorRol,
    };
})();