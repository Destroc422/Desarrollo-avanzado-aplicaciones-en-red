import React, { act } from 'react';
import { createRoot } from 'react-dom/client';
import App from './App';
import { AuthProvider } from './features/auth/AuthContext';
import { getCurrentUser, logout } from './api/auth';
import { getBusinessInfo, listServiceAddons, listServiceAddonsAdmin } from './api/business';
import { listCocktailCategories, listCocktails, listCocktailsAdmin } from './api/cocktails';
import { listAllOrders, listMyOrders } from './api/orders';

jest.mock('./api/auth', () => ({
  getCurrentUser: jest.fn(),
  login: jest.fn(),
  logout: jest.fn(),
  register: jest.fn(),
}));
jest.mock('./api/business', () => ({
  getBusinessInfo: jest.fn(),
  listServiceAddons: jest.fn(),
  searchExternalRecipes: jest.fn(),
  createServiceAddon: jest.fn(),
  deleteServiceAddon: jest.fn(),
  listServiceAddonsAdmin: jest.fn(),
  updateServiceAddon: jest.fn(),
}));
jest.mock('./api/cocktails', () => ({
  listCocktailCategories: jest.fn(),
  listCocktails: jest.fn(),
  createCocktail: jest.fn(),
  deleteCocktail: jest.fn(),
  listCocktailsAdmin: jest.fn(),
  updateCocktail: jest.fn(),
  uploadCocktailImage: jest.fn(),
}));
jest.mock('./api/orders', () => ({
  createOrder: jest.fn(),
  getPaymentConfig: jest.fn(),
  listMyOrders: jest.fn(),
  listAllOrders: jest.fn(),
  updateOrderStatus: jest.fn(),
}));

describe('catálogo principal', () => {
  let container;
  let root;

  beforeEach(() => {
    window.IS_REACT_ACT_ENVIRONMENT = true;
    localStorage.clear();
    container = document.createElement('div');
    document.body.appendChild(container);
    root = createRoot(container);
    getCurrentUser.mockRejectedValue(new Error('Sin sesión'));
    getBusinessInfo.mockResolvedValue({ name: 'El Grillo' });
    listServiceAddons.mockResolvedValue([]);
    listServiceAddonsAdmin.mockResolvedValue([]);
    listCocktailCategories.mockResolvedValue([]);
    listCocktailsAdmin.mockResolvedValue([]);
    listAllOrders.mockResolvedValue([]);
    listMyOrders.mockResolvedValue([]);
    window.scrollTo = jest.fn();
  });

  afterEach(() => {
    act(() => root.unmount());
    container.remove();
    jest.clearAllMocks();
  });

  async function renderApp() {
    await act(async () => {
      root.render(<AuthProvider><App /></AuthProvider>);
      await new Promise((resolve) => setTimeout(resolve, 0));
    });
  }

  test('anuncia la carga del menú y luego muestra el estado vacío', async () => {
    let resolveCatalog;
    listCocktails.mockReturnValue(new Promise((resolve) => { resolveCatalog = resolve; }));
    await act(async () => {
      root.render(<AuthProvider><App /></AuthProvider>);
      await Promise.resolve();
    });
    expect(container.textContent).toContain('Cargando menú…');

    await act(async () => {
      resolveCatalog({ items: [], total: 0, page: 1, page_size: 48 });
      await new Promise((resolve) => setTimeout(resolve, 0));
    });
    expect(container.textContent).toContain('El menú se está preparando');
  });

  test('muestra un error recuperable si la API del catálogo falla', async () => {
    listCocktails.mockRejectedValue(new Error('API no disponible'));
    await renderApp();

    expect(container.textContent).toContain('No se pudo cargar el menú.');
    expect(container.querySelector('[role="alert"]')).not.toBeNull();
  });

  test('permite al personal abrir el formulario de administración', async () => {
    getCurrentUser.mockResolvedValue({ username: 'admin', full_name: 'Administradora', role: 'admin' });
    listCocktails.mockResolvedValue({ items: [], total: 0, page: 1, page_size: 48 });
    await renderApp();

    const adminButton = [...container.querySelectorAll('button')].find((button) => button.textContent.includes('Administración'));
    await act(async () => adminButton.click());

    expect(container.textContent).toContain('Agregar producto al menú');
    expect(container.querySelector('form.admin-form')).not.toBeNull();
  });

  test('cierra la sesión desde administración y vuelve al catálogo', async () => {
    getCurrentUser.mockResolvedValue({ username: 'admin', full_name: 'Administradora', role: 'admin' });
    listCocktails.mockResolvedValue({ items: [], total: 0, page: 1, page_size: 48 });
    await renderApp();
    const adminButton = [...container.querySelectorAll('button')].find((button) => button.textContent.includes('Administración'));
    await act(async () => adminButton.click());

    const signOutButton = [...container.querySelectorAll('button')].find((button) => button.textContent.includes('Cerrar sesión'));
    await act(async () => {
      signOutButton.click();
      await Promise.resolve();
    });

    expect(logout).toHaveBeenCalledTimes(1);
    expect(container.textContent).toContain('Sesión cerrada.');
    expect(container.querySelector('.hero')).not.toBeNull();
  });
});
